"""
教学路由 —— 教师端功能（增强版）
新增：班级成员管理、学生 CRUD、作业列表、题库管理
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr
from datetime import datetime

from tortoise.expressions import Q

from app.core.dependencies import get_current_teacher, get_current_user
from app.core.security import get_password_hash
from app.models.user import User, ClassRoom, ClassMember, StudentProfile
from app.models.assessment import Assignment, AssignmentSubmission
from app.models.course import Question, KnowledgePoint

router = APIRouter(prefix="/teaching", tags=["教学辅助"])


# ========= 班级管理 =========

class CreateClassRequest(BaseModel):
    name: str
    description: str = ""


@router.post("/classes", summary="创建班级")
async def create_class(
    req: CreateClassRequest,
    teacher: User = Depends(get_current_teacher),
):
    cls = await ClassRoom.create(
        name=req.name,
        teacher=teacher,
        description=req.description,
    )
    return {"id": cls.id, "name": cls.name, "message": "班级创建成功"}


@router.get("/classes", summary="获取我的班级列表")
async def get_my_classes(teacher: User = Depends(get_current_teacher)):
    classes = await ClassRoom.filter(teacher=teacher, is_active=True)
    result = []
    for cls in classes:
        member_count = await ClassMember.filter(classroom=cls).count()
        result.append({
            "id": cls.id,
            "name": cls.name,
            "description": cls.description,
            "member_count": member_count,
            "created_at": cls.created_at.isoformat(),
        })
    return {"classes": result}


class UpdateClassRequest(BaseModel):
    name: str | None = None
    description: str | None = None


@router.put("/classes/{class_id}", summary="编辑班级")
async def update_class(
    class_id: int,
    req: UpdateClassRequest,
    teacher: User = Depends(get_current_teacher),
):
    """编辑班级名称或描述"""
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher, is_active=True)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")

    if req.name is not None:
        cls.name = req.name
    if req.description is not None:
        cls.description = req.description
    await cls.save()

    member_count = await ClassMember.filter(classroom=cls).count()
    return {
        "id": cls.id,
        "name": cls.name,
        "description": cls.description,
        "member_count": member_count,
        "message": "班级信息已更新",
    }


@router.delete("/classes/{class_id}", summary="删除班级")
async def delete_class(
    class_id: int,
    teacher: User = Depends(get_current_teacher),
):
    """软删除班级（设为不活跃）"""
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher, is_active=True)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")

    cls.is_active = False
    await cls.save()
    return {"message": "班级已删除"}


# ========= 班级成员管理 =========

@router.get("/classes/{class_id}/members", summary="获取班级成员列表")
async def get_class_members(
    class_id: int,
    teacher: User = Depends(get_current_teacher),
):
    """获取指定班级的所有学生成员"""
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")
    
    members = await ClassMember.filter(classroom=cls).prefetch_related("user")
    result = []
    for m in members:
        profile = await StudentProfile.get_or_none(user_id=m.user_id)
        result.append({
            "id": m.id,
            "user_id": m.user_id,
            "username": m.user.username,
            "real_name": m.user.real_name,
            "email": m.user.email,
            "is_active": m.user.is_active,
            "overall_score": profile.overall_score if profile else 0,
            "joined_at": m.joined_at.isoformat(),
        })
    
    return {"members": result, "total": len(result)}


class AddMemberRequest(BaseModel):
    student_ids: list[int]


@router.post("/classes/{class_id}/members", summary="添加班级成员")
async def add_class_members(
    class_id: int,
    req: AddMemberRequest,
    teacher: User = Depends(get_current_teacher),
):
    """批量添加学生到班级"""
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")
    
    added = 0
    skipped = 0
    for sid in req.student_ids:
        student = await User.get_or_none(id=sid, role="student", is_active=True)
        if not student:
            skipped += 1
            continue
        
        # 检查是否已在班级中
        if await ClassMember.exists(classroom=cls, user=student):
            skipped += 1
            continue
        
        await ClassMember.create(classroom=cls, user=student)
        added += 1
    
    return {
        "message": f"成功添加 {added} 名学生",
        "added": added,
        "skipped": skipped,
    }


@router.delete("/classes/{class_id}/members/{member_id}", summary="移除班级成员")
async def remove_class_member(
    class_id: int,
    member_id: int,
    teacher: User = Depends(get_current_teacher),
):
    """从班级中移除学生"""
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")
    
    member = await ClassMember.get_or_none(id=member_id, classroom=cls)
    if not member:
        raise HTTPException(status_code=404, detail="成员不存在")
    
    await member.delete()
    return {"message": "成员已移除"}


@router.get("/students/search", summary="搜索学生")
async def search_students(
    keyword: str = "",
    class_id: int | None = None,
    teacher: User = Depends(get_current_teacher),
):
    """搜索可添加的学生（按用户名或姓名），支持按班级过滤"""
    if keyword:
        users = await User.filter(
            Q(role="student", is_active=True, username__icontains=keyword)
            | Q(role="student", is_active=True, real_name__icontains=keyword)
        ).limit(30)
    else:
        # 空关键词返回所有活跃学生
        users = await User.filter(role="student", is_active=True).order_by("real_name", "username").limit(50)
    
    # 获取班级已有成员（如果指定了 class_id）
    existing_member_ids = set()
    if class_id:
        cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher)
        if cls:
            member_records = await ClassMember.filter(classroom=cls)
            existing_member_ids = {m.user_id for m in member_records}
    
    result = []
    for u in users:
        # 获取学生当前所属班级
        memberships = await ClassMember.filter(user_id=u.id).prefetch_related("classroom")
        class_names = [m.classroom.name for m in memberships if m.classroom]
        
        result.append({
            "id": u.id,
            "username": u.username,
            "real_name": u.real_name,
            "email": u.email,
            "in_current_class": u.id in existing_member_ids,
            "current_classes": class_names,
        })
    
    return {"students": result}


# ========= 学生 CRUD =========

class CreateStudentRequest(BaseModel):
    username: str
    real_name: str = ""
    email: str = ""
    password: str = "123456"


class UpdateStudentRequest(BaseModel):
    real_name: str | None = None
    email: str | None = None
    password: str | None = None
    is_active: bool | None = None


@router.get("/students", summary="获取学生列表")
async def get_students(
    keyword: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    teacher: User = Depends(get_current_teacher),
):
    """分页获取学生列表，支持搜索"""
    query = User.filter(role="student")
    if keyword:
        query = query.filter(
            Q(username__icontains=keyword)
            | Q(real_name__icontains=keyword)
            | Q(email__icontains=keyword)
        )

    total = await query.count()
    students = await query.order_by("-created_at").offset((page - 1) * page_size).limit(page_size)

    result = []
    for u in students:
        profile = await StudentProfile.get_or_none(user_id=u.id)
        # 获取该学生加入的班级
        memberships = await ClassMember.filter(user_id=u.id).prefetch_related("classroom")
        class_names = [m.classroom.name for m in memberships if m.classroom]

        result.append({
            "id": u.id,
            "username": u.username,
            "real_name": u.real_name,
            "email": u.email,
            "is_active": u.is_active,
            "overall_score": profile.overall_score if profile else 0,
            "classes": class_names,
            "created_at": u.created_at.isoformat(),
        })

    return {"students": result, "total": total, "page": page, "page_size": page_size}


@router.post("/students", summary="创建学生账号")
async def create_student(
    req: CreateStudentRequest,
    teacher: User = Depends(get_current_teacher),
):
    """创建学生账号"""
    # 检查用户名和邮箱唯一性
    if await User.exists(username=req.username):
        raise HTTPException(status_code=400, detail="用户名已存在")
    if req.email and await User.exists(email=req.email):
        raise HTTPException(status_code=400, detail="邮箱已被使用")

    user = await User.create(
        username=req.username,
        real_name=req.real_name,
        email=req.email or f"{req.username}@school.local",
        hashed_password=get_password_hash(req.password),
        role="student",
    )
    # 自动创建学生画像
    await StudentProfile.create(user=user)

    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "message": "学生账号创建成功",
    }


@router.put("/students/{student_id}", summary="编辑学生信息")
async def update_student(
    student_id: int,
    req: UpdateStudentRequest,
    teacher: User = Depends(get_current_teacher),
):
    """编辑学生信息"""
    student = await User.get_or_none(id=student_id, role="student")
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    if req.real_name is not None:
        student.real_name = req.real_name
    if req.email is not None:
        if req.email != student.email and await User.exists(email=req.email):
            raise HTTPException(status_code=400, detail="邮箱已被使用")
        student.email = req.email
    if req.password is not None:
        student.hashed_password = get_password_hash(req.password)
    if req.is_active is not None:
        student.is_active = req.is_active

    await student.save()

    profile = await StudentProfile.get_or_none(user_id=student.id)
    memberships = await ClassMember.filter(user_id=student.id).prefetch_related("classroom")
    class_names = [m.classroom.name for m in memberships if m.classroom]

    return {
        "id": student.id,
        "username": student.username,
        "real_name": student.real_name,
        "email": student.email,
        "is_active": student.is_active,
        "overall_score": profile.overall_score if profile else 0,
        "classes": class_names,
        "message": "学生信息已更新",
    }


@router.delete("/students/{student_id}", summary="删除学生账号")
async def delete_student(
    student_id: int,
    teacher: User = Depends(get_current_teacher),
):
    """软删除学生账号（设为不活跃）"""
    student = await User.get_or_none(id=student_id, role="student")
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    student.is_active = False
    await student.save()
    # 同时移除所有班级成员关系
    await ClassMember.filter(user_id=student_id).delete()

    return {"message": "学生账号已停用并移出所有班级"}


class AssignStudentRequest(BaseModel):
    class_ids: list[int]


@router.post("/students/{student_id}/assign", summary="分配学生到班级")
async def assign_student_to_classes(
    student_id: int,
    req: AssignStudentRequest,
    teacher: User = Depends(get_current_teacher),
):
    """将学生分配到教师的指定班级（可同时分配多个）"""
    student = await User.get_or_none(id=student_id, role="student", is_active=True)
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    added = 0
    skipped = 0
    for cid in req.class_ids:
        cls = await ClassRoom.get_or_none(id=cid, teacher=teacher, is_active=True)
        if not cls:
            skipped += 1
            continue
        if await ClassMember.exists(classroom=cls, user=student):
            skipped += 1
            continue
        await ClassMember.create(classroom=cls, user=student)
        added += 1

    return {
        "message": f"成功分配到 {added} 个班级",
        "added": added,
        "skipped": skipped,
    }


@router.get("/students/{student_id}/classes", summary="获取学生所属班级")
async def get_student_classes(
    student_id: int,
    teacher: User = Depends(get_current_teacher),
):
    """获取学生当前所属的所有班级"""
    student = await User.get_or_none(id=student_id, role="student")
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    memberships = await ClassMember.filter(user_id=student_id).prefetch_related("classroom")
    result = []
    for m in memberships:
        if m.classroom:
            result.append({
                "id": m.classroom.id,
                "name": m.classroom.name,
                "is_mine": m.classroom.teacher_id == teacher.id,
            })

    return {"classes": result}


@router.get("/classes/{class_id}/analytics", summary="班级学情分析")
async def get_class_analytics(
    class_id: int,
    teacher: User = Depends(get_current_teacher),
):
    cls = await ClassRoom.get_or_none(id=class_id, teacher=teacher)
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")
    
    members = await ClassMember.filter(classroom=cls).prefetch_related("user")
    student_ids = [m.user_id for m in members]
    profiles = await StudentProfile.filter(user_id__in=student_ids)
    
    scores = [p.overall_score for p in profiles]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    # 薄弱知识点统计
    all_weak = []
    for p in profiles:
        all_weak.extend(p.weak_points)
    
    weak_counter: dict[str, int] = {}
    for wp in all_weak:
        weak_counter[wp] = weak_counter.get(wp, 0) + 1
    
    weak_top = sorted(weak_counter.items(), key=lambda x: -x[1])[:5]
    
    # 成绩分段
    distribution = {"90-100": 0, "80-89": 0, "70-79": 0, "60-69": 0, "60以下": 0}
    for s in scores:
        if s >= 90:
            distribution["90-100"] += 1
        elif s >= 80:
            distribution["80-89"] += 1
        elif s >= 70:
            distribution["70-79"] += 1
        elif s >= 60:
            distribution["60-69"] += 1
        else:
            distribution["60以下"] += 1
    
    return {
        "class_id": class_id,
        "class_name": cls.name,
        "student_count": len(student_ids),
        "avg_score": round(avg_score, 2),
        "max_score": max(scores) if scores else 0,
        "min_score": min(scores) if scores else 0,
        "score_distribution": distribution,
        "weak_chapters": [{"chapter": w[0], "count": w[1]} for w in weak_top],
    }


# ========= 作业管理 =========

class CreateAssignmentRequest(BaseModel):
    title: str
    assign_type: str = "homework"
    class_id: int | None = None
    chapter: int
    question_count: int = 10
    time_limit_minutes: int = 0
    description: str = ""


@router.post("/assignments", summary="布置作业")
async def create_assignment(
    req: CreateAssignmentRequest,
    teacher: User = Depends(get_current_teacher),
):
    # 获取题目
    kps = await KnowledgePoint.filter(chapter=req.chapter)
    kp_ids = [kp.id for kp in kps]
    questions = await Question.filter(
        knowledge_point_id__in=kp_ids, is_active=True
    ).limit(req.question_count)
    
    if not questions:
        raise HTTPException(status_code=404, detail=f"考点{req.chapter}暂无题目")
    
    assignment = await Assignment.create(
        title=req.title,
        assign_type=req.assign_type,
        classroom_id=req.class_id,
        teacher=teacher,
        knowledge_points=kp_ids,
        question_ids=[q.id for q in questions],
        time_limit_minutes=req.time_limit_minutes,
        description=req.description,
        is_published=True,
    )
    
    return {
        "id": assignment.id,
        "title": assignment.title,
        "question_count": len(questions),
        "message": "作业布置成功",
    }


@router.get("/assignments", summary="获取我布置的作业列表")
async def get_my_assignments(teacher: User = Depends(get_current_teacher)):
    """获取教师自己布置的所有作业"""
    assignments = await Assignment.filter(teacher=teacher).order_by("-created_at")
    
    result = []
    for a in assignments:
        submitted_count = await AssignmentSubmission.filter(assignment=a).count()
        result.append({
            "id": a.id,
            "title": a.title,
            "assign_type": a.assign_type,
            "question_count": len(a.question_ids) if a.question_ids else 0,
            "submitted_count": submitted_count,
            "is_published": a.is_published,
            "created_at": a.created_at.isoformat(),
            "start_time": a.start_time.isoformat() if a.start_time else None,
            "end_time": a.end_time.isoformat() if a.end_time else None,
        })
    
    return {"assignments": result}


@router.get("/assignments/{assignment_id}/submissions", summary="查看作业提交情况")
async def get_submissions(
    assignment_id: int,
    teacher: User = Depends(get_current_teacher),
):
    assignment = await Assignment.get_or_none(id=assignment_id, teacher=teacher)
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    
    submissions = await AssignmentSubmission.filter(
        assignment=assignment
    ).prefetch_related("student")
    
    return {
        "assignment_id": assignment_id,
        "total": len(submissions),
        "submissions": [
            {
                "id": s.id,
                "student_id": s.student.id,
                "student_name": s.student.real_name,
                "score": s.score,
                "status": s.status,
                "ai_feedback": s.ai_feedback,
                "submitted_at": s.submitted_at.isoformat(),
            }
            for s in submissions
        ],
    }
