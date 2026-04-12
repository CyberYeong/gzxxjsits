"""
管理员路由 —— 系统后台管理
"""
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from tortoise.expressions import Q

from app.core.config import settings
from app.core.dependencies import get_current_admin
from app.core.security import get_password_hash
from app.models.user import User, StudentProfile, TeacherProfile, ClassMember, ClassRoom
from app.models.system import SystemLog, SystemConfig, AgentConfig
from app.models.course import KnowledgePoint, LearningResource

router = APIRouter(prefix="/admin", tags=["系统管理"])


# ========= 用户管理 =========

@router.get("/users", summary="获取用户列表")
async def list_users(
    role: str | None = None,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
    admin: User = Depends(get_current_admin),
):
    query = User.all()
    if role:
        query = query.filter(role=role)
    if keyword:
        query = query.filter(
            Q(username__icontains=keyword)
            | Q(real_name__icontains=keyword)
            | Q(email__icontains=keyword)
        )
    
    total = await query.count()
    users = await query.offset((page - 1) * page_size).limit(page_size).values(
        "id", "username", "email", "real_name", "role", "is_active", "created_at"
    )
    
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "users": users,
    }


@router.get("/users/{user_id}", summary="获取用户详情")
async def get_user_detail(
    user_id: int,
    admin: User = Depends(get_current_admin),
):
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    result = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "real_name": user.real_name,
        "role": user.role,
        "avatar": user.avatar,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }
    
    # 学生画像
    if user.role == "student":
        profile = await StudentProfile.get_or_none(user=user)
        if profile:
            result["profile"] = {
                "grade": profile.grade,
                "cognitive_style": profile.cognitive_style,
                "difficulty_preference": profile.difficulty_preference,
                "total_study_time": profile.total_study_time,
                "overall_score": profile.overall_score,
                "weak_points": profile.weak_points,
                "mastered_points": profile.mastered_points,
            }
        # 所属班级
        memberships = await ClassMember.filter(user=user).prefetch_related("classroom").all()
        result["classes"] = [
            {
                "id": m.classroom.id,
                "name": m.classroom.name,
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
            }
            for m in memberships
        ]
    
    # 教师信息
    elif user.role == "teacher":
        profile = await TeacherProfile.get_or_none(user=user)
        if profile:
            result["profile"] = {
                "subject": profile.subject,
                "title": profile.title,
                "bio": profile.bio,
            }
        # 任教班级
        classes = await ClassRoom.filter(teacher=user).all()
        result["classes"] = [
            {"id": c.id, "name": c.name}
            for c in classes
        ]
    
    return result


class CreateUserRequest(BaseModel):
    username: str
    email: str
    password: str
    real_name: str
    role: str = "student"


@router.post("/users", summary="创建用户")
async def create_user(
    req: CreateUserRequest,
    admin: User = Depends(get_current_admin),
):
    if await User.exists(username=req.username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    if await User.exists(email=req.email):
        raise HTTPException(status_code=400, detail="邮箱已被使用")
    
    user = await User.create(
        username=req.username,
        email=req.email,
        hashed_password=get_password_hash(req.password),
        real_name=req.real_name,
        role=req.role,
    )
    
    if req.role == "student":
        await StudentProfile.create(user=user)
    elif req.role == "teacher":
        await TeacherProfile.create(user=user)
    
    # 记录操作日志
    await SystemLog.create(
        user=admin,
        action="create_user",
        resource=f"user:{user.id}",
        detail={"username": req.username, "role": req.role},
        agent_type="system",
    )
    
    return {"id": user.id, "username": user.username, "role": user.role, "message": "用户创建成功"}


class UpdateUserRequest(BaseModel):
    real_name: str | None = None
    email: str | None = None
    password: str | None = None
    role: str | None = None
    is_active: bool | None = None


@router.put("/users/{user_id}", summary="更新用户信息")
async def update_user(
    user_id: int,
    req: UpdateUserRequest,
    admin: User = Depends(get_current_admin),
):
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 不允许修改自己的角色或禁用自己
    if user.id == admin.id:
        if req.role is not None and req.role != user.role:
            raise HTTPException(status_code=400, detail="不能修改自己的角色")
        if req.is_active is False:
            raise HTTPException(status_code=400, detail="不能禁用自己")
    
    old_role = user.role
    
    if req.real_name is not None:
        user.real_name = req.real_name
    if req.email is not None:
        if await User.exists(email=req.email, id__not=user_id):
            raise HTTPException(status_code=400, detail="邮箱已被其他用户使用")
        user.email = req.email
    if req.password is not None:
        user.hashed_password = get_password_hash(req.password)
    if req.role is not None:
        user.role = req.role
    if req.is_active is not None:
        user.is_active = req.is_active
    
    await user.save()
    
    # 角色变更时处理 profile
    if req.role is not None and req.role != old_role:
        # 删除旧 profile
        if old_role == "student":
            await StudentProfile.filter(user=user).delete()
        elif old_role == "teacher":
            await TeacherProfile.filter(user=user).delete()
        # 创建新 profile
        if req.role == "student":
            await StudentProfile.get_or_create(user=user)
        elif req.role == "teacher":
            await TeacherProfile.get_or_create(user=user)
    
    await SystemLog.create(
        user=admin,
        action="update_user",
        resource=f"user:{user_id}",
        detail={"real_name": req.real_name, "email": req.email, "role": req.role, "is_active": req.is_active},
        agent_type="system",
    )
    
    return {"message": "用户信息已更新"}


@router.delete("/users/{user_id}", summary="删除用户")
async def delete_user(
    user_id: int,
    admin: User = Depends(get_current_admin),
):
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    
    # 移出所有班级
    await ClassMember.filter(user=user).delete()
    
    # 删除 profile
    if user.role == "student":
        await StudentProfile.filter(user=user).delete()
    elif user.role == "teacher":
        await TeacherProfile.filter(user=user).delete()
    
    # 如果是教师，其创建的班级设为不活跃
    await ClassRoom.filter(teacher=user).update(is_active=False)
    
    # 软删除：禁用并改用户名标记
    old_username = user.username
    user.is_active = False
    user.username = f"__deleted_{user.id}_{user.username}"
    user.email = f"__deleted_{user.id}_{user.email}"
    await user.save()
    
    await SystemLog.create(
        user=admin,
        action="delete_user",
        resource=f"user:{user_id}",
        detail={"username": old_username, "role": user.role},
        agent_type="system",
    )
    
    return {"message": "用户已删除"}


@router.post("/users/{user_id}/reset-password", summary="重置用户密码")
async def reset_user_password(
    user_id: int,
    admin: User = Depends(get_current_admin),
):
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    new_password = "123456"
    user.hashed_password = get_password_hash(new_password)
    await user.save()
    
    await SystemLog.create(
        user=admin,
        action="reset_password",
        resource=f"user:{user_id}",
        detail={"username": user.username},
        agent_type="system",
    )
    
    return {"message": f"密码已重置为 {new_password}"}


# ========= 班级成员管理 =========

@router.get("/classes", summary="获取所有班级列表")
async def list_all_classes(admin: User = Depends(get_current_admin)):
    """管理员获取所有班级及其成员数"""
    classes = await ClassRoom.filter(is_active=True).prefetch_related("teacher").all()
    result = []
    for cr in classes:
        member_count = await ClassMember.filter(classroom=cr).count()
        result.append({
            "id": cr.id,
            "name": cr.name,
            "description": cr.description,
            "teacher_name": cr.teacher.real_name if cr.teacher else "",
            "teacher_id": cr.teacher_id,
            "member_count": member_count,
            "created_at": cr.created_at.isoformat() if cr.created_at else None,
        })
    return {"classes": result}


@router.get("/classes/{class_id}/members", summary="获取班级成员列表")
async def get_class_members(
    class_id: int,
    admin: User = Depends(get_current_admin),
):
    """管理员查看指定班级的所有成员"""
    classroom = await ClassRoom.get_or_none(id=class_id, is_active=True)
    if not classroom:
        raise HTTPException(status_code=404, detail="班级不存在")

    members = await ClassMember.filter(classroom=classroom).prefetch_related("user").all()
    result = []
    for m in members:
        u = m.user
        # 获取学生画像
        profile = await StudentProfile.get_or_none(user=u)
        result.append({
            "id": m.id,
            "user_id": u.id,
            "username": u.username,
            "real_name": u.real_name,
            "email": u.email,
            "overall_score": profile.overall_score if profile else 0,
            "joined_at": m.joined_at.isoformat() if m.joined_at else None,
        })
    return {"members": result, "total": len(result)}


class AdminAddMembersRequest(BaseModel):
    student_ids: list[int]


@router.post("/classes/{class_id}/members", summary="批量添加学生到班级")
async def admin_add_class_members(
    class_id: int,
    req: AdminAddMembersRequest,
    admin: User = Depends(get_current_admin),
):
    """管理员将学生分配到指定班级"""
    classroom = await ClassRoom.get_or_none(id=class_id, is_active=True)
    if not classroom:
        raise HTTPException(status_code=404, detail="班级不存在")

    added = 0
    skipped = 0
    for sid in req.student_ids:
        user = await User.get_or_none(id=sid, role="student", is_active=True)
        if not user:
            skipped += 1
            continue
        existing = await ClassMember.get_or_none(classroom=classroom, user=user)
        if existing:
            skipped += 1
            continue
        await ClassMember.create(classroom=classroom, user=user)
        added += 1

    await SystemLog.create(
        user=admin,
        action="admin_add_class_members",
        resource=f"class:{class_id}",
        detail={"added": added, "skipped": skipped},
        agent_type="system",
    )

    return {"message": f"成功添加 {added} 名学生（跳过 {skipped} 名）", "added": added, "skipped": skipped}


@router.delete("/classes/{class_id}/members/{member_id}", summary="从班级移除学生")
async def admin_remove_class_member(
    class_id: int,
    member_id: int,
    admin: User = Depends(get_current_admin),
):
    """管理员从班级中移除指定学生"""
    membership = await ClassMember.get_or_none(id=member_id, classroom_id=class_id)
    if not membership:
        raise HTTPException(status_code=404, detail="成员记录不存在")

    user = await User.get_or_none(id=membership.user_id)
    await membership.delete()

    await SystemLog.create(
        user=admin,
        action="admin_remove_class_member",
        resource=f"class:{class_id}",
        detail={"user_id": membership.user_id, "username": user.username if user else ""},
        agent_type="system",
    )

    return {"message": f"已将学生从班级中移除"}


@router.get("/students/unassigned", summary="获取未分配班级的学生")
async def get_unassigned_students(
    class_id: int | None = None,
    keyword: str | None = None,
    admin: User = Depends(get_current_admin),
):
    """获取所有活跃学生，标记其所在班级。若指定 class_id，则标记是否已在该班级"""
    query = User.filter(role="student", is_active=True)
    if keyword:
        query = query.filter(
            Q(username__icontains=keyword)
            | Q(real_name__icontains=keyword)
        )

    students = await query.all()
    result = []
    for s in students:
        memberships = await ClassMember.filter(user=s).prefetch_related("classroom").all()
        classes_info = [
            {"id": m.classroom.id, "name": m.classroom.name}
            for m in memberships if m.classroom.is_active
        ]
        profile = await StudentProfile.get_or_none(user=s)
        result.append({
            "id": s.id,
            "username": s.username,
            "real_name": s.real_name,
            "email": s.email,
            "overall_score": profile.overall_score if profile else 0,
            "classes": classes_info,
            "in_target_class": any(c["id"] == class_id for c in classes_info) if class_id else False,
        })
    return {"students": result, "total": len(result)}


# ========= 知识库管理 =========

class KnowledgePointRequest(BaseModel):
    code: str
    name: str
    chapter: int
    chapter_name: str
    description: str = ""
    difficulty: int = 3
    content_html: str = ""
    prerequisites: list[int] = []


@router.post("/knowledge-points", summary="添加知识点")
async def add_knowledge_point(
    req: KnowledgePointRequest,
    admin: User = Depends(get_current_admin),
):
    if await KnowledgePoint.exists(code=req.code):
        raise HTTPException(status_code=400, detail="知识点编码已存在")
    
    kp = await KnowledgePoint.create(
        code=req.code,
        name=req.name,
        chapter=req.chapter,
        chapter_name=req.chapter_name,
        description=req.description,
        difficulty=req.difficulty,
        content_html=req.content_html,
        prerequisites=req.prerequisites,
    )
    
    # 异步写入向量库
    try:
        from app.services.vector_service import vector_service
        vector_id = await vector_service.add_knowledge_point(
            kp_id=kp.id,
            kp_code=kp.code,
            kp_name=kp.name,
            content=req.description,
            chapter=req.chapter,
            difficulty=req.difficulty,
        )
        kp.vector_id = vector_id
        await kp.save()
    except Exception as e:
        pass  # 向量库写入失败不阻塞主流程
    
    return {"id": kp.id, "code": kp.code, "message": "知识点添加成功"}


@router.get("/knowledge-points", summary="获取知识点列表")
async def list_knowledge_points(
    chapter: int | None = None,
    admin: User = Depends(get_current_admin),
):
    query = KnowledgePoint.all()
    if chapter:
        query = query.filter(chapter=chapter)
    
    kps = await query.order_by("chapter", "id").values(
        "id", "code", "name", "chapter", "chapter_name", "difficulty"
    )
    return {"knowledge_points": kps, "count": len(kps)}


# ========= 系统监控 =========

@router.get("/stats", summary="系统统计数据")
async def get_system_stats(admin: User = Depends(get_current_admin)):
    from app.models.learning import ChatMessage, LearningRecord
    from app.models.course import Question
    
    user_count = await User.all().count()
    student_count = await User.filter(role="student").count()
    teacher_count = await User.filter(role="teacher").count()
    question_count = await Question.all().count()
    chat_count = await ChatMessage.all().count()
    resource_count = await LearningResource.all().count()
    
    return {
        "users": {
            "total": user_count,
            "students": student_count,
            "teachers": teacher_count,
            "admins": user_count - student_count - teacher_count,
        },
        "content": {
            "questions": question_count,
            "resources": resource_count,
            "chat_messages": chat_count,
        },
    }


@router.get("/logs", summary="系统操作日志")
async def get_logs(
    limit: int = 50,
    action: str | None = None,
    admin: User = Depends(get_current_admin),
):
    query = SystemLog.all().order_by("-created_at")
    if action:
        query = query.filter(action__contains=action)
    
    logs = await query.limit(limit).values(
        "id", "action", "resource", "status", "ip_address", "latency_ms", "created_at"
    )
    return {"logs": logs, "count": len(logs)}


# ========= 智能体配置 =========

@router.get("/ollama/status", summary="获取 Ollama 服务状态")
async def get_ollama_status(admin: User = Depends(get_current_admin)):
    """获取 Ollama 连接状态和当前配置"""
    connected = False
    model_count = 0
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.ollama_base_url}/api/tags")
            if resp.status_code == 200:
                connected = True
                model_count = len(resp.json().get("models", []))
    except Exception:
        pass

    return {
        "connected": connected,
        "base_url": settings.ollama_base_url,
        "default_model": settings.ollama_model,
        "embed_model": settings.ollama_embed_model,
        "model_count": model_count,
    }


@router.get("/ollama/models", summary="获取 Ollama 可用模型列表")
async def get_ollama_models(admin: User = Depends(get_current_admin)):
    """从 Ollama 动态获取所有可用模型，分为聊天模型和嵌入模型"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{settings.ollama_base_url}/api/tags")
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"无法连接 Ollama 服务: {e}")

    models = data.get("models", [])
    chat_models = []
    embed_models = []

    for m in models:
        name = m["name"]
        size_gb = round(m.get("size", 0) / 1e9, 1)
        info = {
            "name": name,
            "size_gb": size_gb,
            "modified_at": m.get("modified_at", ""),
            "family": m.get("details", {}).get("family", ""),
        }
        # 嵌入模型通常包含 embed / embedding 关键词
        if "embed" in name.lower():
            embed_models.append(info)
        else:
            chat_models.append(info)

    return {
        "chat_models": chat_models,
        "embed_models": embed_models,
        "total": len(models),
    }


@router.get("/agents/config", summary="获取智能体配置")
async def get_agent_configs(admin: User = Depends(get_current_admin)):
    configs = await AgentConfig.all().values(
        "id", "agent_name", "model_name", "temperature", "max_tokens", "is_enabled"
    )
    return {"configs": configs}


class UpdateAgentConfigRequest(BaseModel):
    model_name: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    system_prompt: str | None = None
    is_enabled: bool | None = None


class UpdateEmbedModelRequest(BaseModel):
    embed_model: str


@router.patch("/agents/config/{agent_name}", summary="更新智能体配置")
async def update_agent_config(
    agent_name: str,
    req: UpdateAgentConfigRequest,
    admin: User = Depends(get_current_admin),
):
    config, _ = await AgentConfig.get_or_create(
        agent_name=agent_name,
        defaults={"model_name": settings.ollama_model, "temperature": 0.5, "max_tokens": 2048},
    )
    
    if req.model_name is not None:
        config.model_name = req.model_name
    if req.temperature is not None:
        config.temperature = req.temperature
    if req.max_tokens is not None:
        config.max_tokens = req.max_tokens
    if req.system_prompt is not None:
        config.system_prompt = req.system_prompt
    if req.is_enabled is not None:
        config.is_enabled = req.is_enabled
    
    await config.save()

    # 清除 LLM 缓存，使新配置生效
    from app.services.llm_factory import clear_llm_cache, update_agent_model
    clear_llm_cache()
    update_agent_model(agent_name, config.model_name, config.temperature, config.max_tokens)

    return {"message": f"智能体 {agent_name} 配置已更新"}


@router.put("/ollama/embed-model", summary="更新嵌入模型配置")
async def update_embed_model(
    req: UpdateEmbedModelRequest,
    admin: User = Depends(get_current_admin),
):
    """更新全局嵌入模型，并写入 .env 持久化"""
    import os
    from pathlib import Path

    settings.ollama_embed_model = req.embed_model

    # 清除嵌入模型缓存
    from app.services.llm_factory import clear_embed_cache
    clear_embed_cache()

    # 写入 .env 持久化
    env_path = Path(__file__).resolve().parent.parent.parent.parent / ".env"
    lines = []
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith("OLLAMA_EMBED_MODEL="):
            lines[i] = f"OLLAMA_EMBED_MODEL={req.embed_model}\n"
            found = True
            break
    if not found:
        lines.append(f"OLLAMA_EMBED_MODEL={req.embed_model}\n")
    
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    return {"message": f"嵌入模型已更新为 {req.embed_model}"}
