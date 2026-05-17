"""
学习路由 —— 学生端学习功能（增强版）
新增：学习地图API、学生端作业API
"""
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime

from app.core.dependencies import get_current_user, get_current_student
from app.models.user import User, StudentProfile, ClassMember, ClassRoom
from app.models.learning import LearningPath, LearningRecord, PracticeSession, PracticeAnswer
from app.models.course import KnowledgePoint, Question
from app.models.assessment import Assignment, AssignmentSubmission

router = APIRouter(prefix="/learning", tags=["个性化学习"])


def normalize_options(options) -> dict:
    """将各种格式的选项统一为 {"A": "...", "B": "...", "C": "...", "D": "..."} 格式
    
    支持的输入格式：
    1. {"A": "...", "B": "..."} — 已标准化的对象
    2. ["A.选项内容", "B.选项内容"] — 真题导入的数组格式（含前缀）
    3. ["选项内容", "选项内容"] — 纯文本数组
    4. [{"label": "A", "text": "..."}] — 解析中间格式
    """
    if not options:
        return {}
    
    # 已经是标准对象格式
    if isinstance(options, dict):
        # 检查值是否还带着 A. 前缀（双重格式问题）
        result = {}
        for key, val in options.items():
            if isinstance(val, str):
                # 去掉开头的 "A." "B." 等前缀
                val = re.sub(r'^[A-Da-d][\.．、:：]\s*', '', val)
            result[key] = val
        return result
    
    # 数组格式
    if isinstance(options, list):
        result = {}
        for i, item in enumerate(options):
            if isinstance(item, dict):
                # {"label": "A", "text": "..."} 格式
                label = item.get("label", chr(65 + i))
                text = item.get("text", "")
                result[label.upper()] = text
            elif isinstance(item, str):
                # "A.选项内容" 或纯文本
                match = re.match(r'^([A-Da-d])[\.．、:：]\s*(.*)', item)
                if match:
                    result[match.group(1).upper()] = match.group(2).strip()
                else:
                    result[chr(65 + i)] = item.strip()
        return result
    
    return {}


# ========= 学习路径 =========

@router.get("/path", summary="获取学习路径")
async def get_my_path(current_user: User = Depends(get_current_student)):
    path = await LearningPath.get_or_none(student_id=current_user.id, is_active=True)
    if not path:
        return {"path": None, "message": "暂无学习路径，请通过AI对话生成"}
    
    return {
        "path": {
            "id": path.id,
            "title": path.title,
            "nodes": path.path_nodes,
            "current_index": path.current_node_index,
            "completion_rate": path.completion_rate,
        }
    }


@router.get("/profile", summary="获取学生画像")
async def get_my_profile(current_user: User = Depends(get_current_student)):
    profile = await StudentProfile.get_or_none(user_id=current_user.id)
    if not profile:
        return {"profile": None}
    
    return {
        "profile": {
            "overall_score": profile.overall_score,
            "difficulty_preference": profile.difficulty_preference,
            "cognitive_style": profile.cognitive_style,
            "total_study_time": profile.total_study_time,
            "weak_points": profile.weak_points,
            "mastered_points": profile.mastered_points,
        }
    }


# ========= 学习地图（增强） ==========

@router.get("/map", summary="获取学习地图数据")
async def get_learning_map(current_user: User = Depends(get_current_student)):
    """获取10大考点的完整学习地图：题库数量、练习统计、掌握情况（优化版：批量查询）"""
    from tortoise.functions import Count

    profile = await StudentProfile.get_or_none(user_id=current_user.id)
    mastered = profile.mastered_points if profile else []
    weak = profile.weak_points if profile else []

    # 批量查询所有知识点，按 chapter 分组
    all_kps = await KnowledgePoint.all()
    kp_by_chapter: dict[int, list] = {ch: [] for ch in range(1, 11)}
    kp_id_to_chapter: dict[int, int] = {}
    for kp in all_kps:
        kp_by_chapter[kp.chapter].append(kp)
        kp_id_to_chapter[kp.id] = kp.chapter

    # 批量查询每个知识点的题数（只统计有答案的）
    all_kp_ids = list(kp_id_to_chapter.keys())
    question_counts_raw = await Question.filter(
        knowledge_point_id__in=all_kp_ids, is_active=True
    ).exclude(answer="").exclude(answer=None).group_by("knowledge_point_id").annotate(
        q_count=Count("id"),
    ).values("knowledge_point_id", "q_count")
    question_counts = {r["knowledge_point_id"]: r["q_count"] for r in question_counts_raw}

    # 批量查询该学生的所有练习会话
    all_sessions = await PracticeSession.filter(student_id=current_user.id)

    # 按考点聚合练习数据
    chapter_practice: dict[int, dict] = {ch: {"count": 0, "total_answered": 0, "total_correct": 0, "score_sum": 0.0} for ch in range(1, 11)}
    for session in all_sessions:
        # 简化：每个会话归属到其主要知识点（取第一个）
        if session.knowledge_points and isinstance(session.knowledge_points, list) and len(session.knowledge_points) > 0:
            first_kp_id = session.knowledge_points[0]
            ch = kp_id_to_chapter.get(first_kp_id, 0)
        else:
            ch = 0  # 无知识点关联

        if ch == 0:
            # 无考点归属的会话，分摊到所有考点（按比例不太合理，暂时跳过）
            continue

        chapter_practice[ch]["count"] += 1
        chapter_practice[ch]["total_answered"] += session.answered_questions
        chapter_practice[ch]["total_correct"] += session.correct_count
        if session.score > 0:
            chapter_practice[ch]["score_sum"] += session.score

    chapters = []
    for ch_num in range(1, 11):
        kps = kp_by_chapter[ch_num]
        kp_ids = [kp.id for kp in kps]

        # 题数：从预查询结果汇总
        q_count = sum(question_counts.get(kp_id, 0) for kp_id in kp_ids)

        # 练习统计：从预聚合结果
        practice = chapter_practice[ch_num]
        total_practice = practice["count"]
        avg_score = round(practice["score_sum"] / total_practice, 1) if total_practice > 0 else 0
        correct_rate = round(practice["total_correct"] / practice["total_answered"] * 100, 1) if practice["total_answered"] > 0 else 0

        # 状态判定
        is_mastered = f"chapter_{ch_num}" in mastered
        is_weak = f"chapter_{ch_num}" in weak
        status = "mastered" if is_mastered else ("weak" if is_weak else ("learning" if total_practice > 0 else "locked"))

        chapters.append({
            "chapter": ch_num,
            "name": kps[0].chapter_name if kps else f"考点{ch_num}",
            "knowledge_point_count": len(kps),
            "question_count": q_count,
            "practice_count": total_practice,
            "avg_score": avg_score,
            "correct_rate": correct_rate,
            "total_answered": practice["total_answered"],
            "status": status,
            "is_mastered": is_mastered,
            "is_weak": is_weak,
        })

    return {
        "chapters": chapters,
        "overall_score": profile.overall_score if profile else 0,
        "total_study_time": profile.total_study_time if profile else 0,
        "mastered_count": sum(1 for c in chapters if c["status"] == "mastered"),
        "learning_count": sum(1 for c in chapters if c["status"] == "learning"),
        "weak_count": sum(1 for c in chapters if c["status"] == "weak"),
    }


@router.get("/chapters", summary="获取考点列表")
async def get_chapters():
    """获取10大考点及其知识点统计（优化版：批量查询）"""
    from tortoise.functions import Count

    # 批量查询所有知识点
    all_kps = await KnowledgePoint.all()
    kp_by_chapter: dict[int, list] = {ch: [] for ch in range(1, 11)}
    all_kp_ids = []
    for kp in all_kps:
        kp_by_chapter[kp.chapter].append(kp)
        all_kp_ids.append(kp.id)

    # 批量查询题目数量（只统计有答案的）
    question_counts_raw = await Question.filter(
        knowledge_point_id__in=all_kp_ids, is_active=True
    ).exclude(answer="").exclude(answer=None).group_by("knowledge_point_id").annotate(
        q_count=Count("id"),
    ).values("knowledge_point_id", "q_count")
    question_counts = {r["knowledge_point_id"]: r["q_count"] for r in question_counts_raw}

    chapters = []
    for ch_num in range(1, 11):
        kps = kp_by_chapter.get(ch_num, [])
        q_count = sum(question_counts.get(kp.id, 0) for kp in kps)

        if kps:
            chapters.append({
                "chapter": ch_num,
                "name": kps[0].chapter_name if kps else f"考点{ch_num}",
                "knowledge_point_count": len(kps),
                "question_count": q_count,
            })

    return {"chapters": chapters}


@router.get("/chapter/{chapter_num}", summary="获取考点知识点")
async def get_chapter_detail(chapter_num: int):
    if chapter_num < 1 or chapter_num > 10:
        raise HTTPException(status_code=400, detail="考点编号需在 1-10 之间")
    
    kps = await KnowledgePoint.filter(chapter=chapter_num).order_by("id")
    return {
        "chapter": chapter_num,
        "knowledge_points": [
            {
                "id": kp.id,
                "code": kp.code,
                "name": kp.name,
                "difficulty": kp.difficulty,
                "description": kp.description,
                "content_html": kp.content_html,
            }
            for kp in kps
        ],
    }


# ========= 练习模块 =========

class StartPracticeRequest(BaseModel):
    chapter: int
    difficulty: int = 3
    question_count: int = 10


@router.post("/practice/start", summary="开始练习")
async def start_practice(
    req: StartPracticeRequest,
    current_user: User = Depends(get_current_student),
):
    """开始一次练习，从题库随机抽取题目"""
    # 获取该考点知识点
    kps = await KnowledgePoint.filter(chapter=req.chapter)
    kp_ids = [kp.id for kp in kps]
    
    # 从题库抽题（先精确匹配难度，不够则扩展）—— 只抽有答案的题
    questions = await Question.filter(
        knowledge_point_id__in=kp_ids,
        difficulty=req.difficulty,
        is_active=True,
    ).exclude(answer="").exclude(answer=None).limit(req.question_count)
    
    if len(questions) < req.question_count:
        extra = await Question.filter(
            knowledge_point_id__in=kp_ids,
            is_active=True,
        ).exclude(answer="").exclude(answer=None).limit(req.question_count).exclude(id__in=[q.id for q in questions])
        questions = list(questions) + list(extra)
    
    questions = questions[:req.question_count]
    
    if not questions:
        raise HTTPException(status_code=404, detail=f"考点{req.chapter}暂无题目，请先通过AI生成练习题")
    
    # 创建练习会话
    session = await PracticeSession.create(
        student=current_user,
        session_type="practice",
        title=f"考点{req.chapter} 练习",
        knowledge_points=kp_ids,
        total_questions=len(questions),
    )
    
    return {
        "session_id": session.id,
        "questions": [
            {
                "id": q.id,
                "stem": q.stem,
                "type": q.q_type,
                "options": normalize_options(q.options),
                "difficulty": q.difficulty,
            }
            for q in questions
        ],
    }


class SubmitAnswerRequest(BaseModel):
    session_id: int
    question_id: int
    answer: str
    time_spent_seconds: int = 0


@router.post("/practice/submit", summary="提交答案")
async def submit_answer(
    req: SubmitAnswerRequest,
    current_user: User = Depends(get_current_student),
):
    session = await PracticeSession.get_or_none(id=req.session_id, student=current_user)
    if not session:
        raise HTTPException(status_code=404, detail="练习会话不存在")
    
    question = await Question.get_or_none(id=req.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    
    is_correct = req.answer.strip().upper() == question.answer.strip().upper()
    
    answer_record = await PracticeAnswer.create(
        session=session,
        question=question,
        student_answer=req.answer,
        is_correct=is_correct,
        score=1.0 if is_correct else 0.0,
        time_spent_seconds=req.time_spent_seconds,
    )
    
    # 更新会话统计
    session.answered_questions += 1
    if is_correct:
        session.correct_count += 1
    session.score = (session.correct_count / session.total_questions) * 100
    await session.save()
    
    return {
        "is_correct": is_correct,
        "correct_answer": question.answer,
        "analysis": question.analysis,
        "current_score": session.score,
        "answered": session.answered_questions,
        "total": session.total_questions,
    }


@router.get("/progress", summary="获取学习进度")
async def get_learning_progress(current_user: User = Depends(get_current_student)):
    """获取各考点学习进度"""
    profile = await StudentProfile.get_or_none(user_id=current_user.id)
    mastered = profile.mastered_points if profile else []
    weak = profile.weak_points if profile else []
    
    # 获取各考点练习统计
    chapter_stats = []
    for ch in range(1, 11):
        sessions = await PracticeSession.filter(
            student=current_user,
            title__contains=f"考点{ch}",
        ).order_by("-start_time").limit(5)
        
        avg_score = 0.0
        if sessions:
            scores = [s.score for s in sessions if s.score > 0]
            avg_score = sum(scores) / len(scores) if scores else 0.0
        
        chapter_stats.append({
            "chapter": ch,
            "practice_count": len(sessions),
            "avg_score": round(avg_score, 1),
            "is_weak": f"chapter_{ch}" in weak,
            "is_mastered": f"chapter_{ch}" in mastered,
        })
    
    return {
        "chapter_stats": chapter_stats,
        "overall_score": profile.overall_score if profile else 0,
        "total_study_time": profile.total_study_time if profile else 0,
    }


# ========= 学生端作业模块 ==========

@router.get("/assignments", summary="获取我的作业列表")
async def get_my_assignments(current_user: User = Depends(get_current_student)):
    """获取学生所在班级的所有作业"""
    # 获取学生所在班级
    memberships = await ClassMember.filter(user=current_user).prefetch_related("classroom")
    classroom_ids = [m.classroom_id for m in memberships]
    
    # 获取这些班级的作业
    if classroom_ids:
        assignments = await Assignment.filter(
            classroom_id__in=classroom_ids,
            is_published=True,
        ).prefetch_related("teacher").order_by("-created_at")
    else:
        assignments = await Assignment.filter(
            is_published=True,
        ).prefetch_related("teacher").order_by("-created_at")
    
    # 获取学生的提交状态
    result = []
    for a in assignments:
        submission = await AssignmentSubmission.get_or_none(
            assignment=a, student=current_user
        )
        result.append({
            "id": a.id,
            "title": a.title,
            "assign_type": a.assign_type,
            "description": a.description,
            "teacher_name": a.teacher.real_name,
            "total_score": a.total_score,
            "start_time": a.start_time.isoformat() if a.start_time else None,
            "end_time": a.end_time.isoformat() if a.end_time else None,
            "question_count": len(a.question_ids) if a.question_ids else 0,
            "submitted": submission is not None,
            "score": submission.score if submission else None,
            "status": submission.status if submission else "pending",
            "ai_feedback": submission.ai_feedback if submission else "",
            "submitted_at": submission.submitted_at.isoformat() if submission else None,
        })
    
    return {"assignments": result}


@router.get("/assignments/{assignment_id}", summary="获取作业详情")
async def get_assignment_detail(
    assignment_id: int,
    current_user: User = Depends(get_current_student),
):
    """获取作业详情（含题目内容）"""
    assignment = await Assignment.get_or_none(id=assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    
    # 获取题目详情
    questions = []
    if assignment.question_ids:
        for qid in assignment.question_ids:
            q = await Question.get_or_none(id=qid)
            if q:
                questions.append({
                    "id": q.id,
                    "stem": q.stem,
                    "type": q.q_type,
                    "options": normalize_options(q.options),
                    "difficulty": q.difficulty,
                })
    
    # 获取提交记录
    submission = await AssignmentSubmission.get_or_none(
        assignment=assignment, student=current_user
    )
    
    return {
        "assignment": {
            "id": assignment.id,
            "title": assignment.title,
            "assign_type": assignment.assign_type,
            "description": assignment.description,
            "teacher_name": assignment.teacher.real_name if await assignment.teacher else "",
            "total_score": assignment.total_score,
            "time_limit_minutes": assignment.time_limit_minutes,
            "start_time": assignment.start_time.isoformat() if assignment.start_time else None,
            "end_time": assignment.end_time.isoformat() if assignment.end_time else None,
            "auto_grade": assignment.auto_grade,
            "questions": questions,
        },
        "submission": {
            "id": submission.id,
            "answers": submission.answers,
            "score": submission.score,
            "status": submission.status,
            "ai_feedback": submission.ai_feedback,
            "submitted_at": submission.submitted_at.isoformat() if submission else None,
        } if submission else None,
    }


class SubmitAssignmentRequest(BaseModel):
    assignment_id: int
    answers: dict  # question_id -> answer


@router.post("/assignments/submit", summary="提交作业")
async def submit_assignment(
    req: SubmitAssignmentRequest,
    current_user: User = Depends(get_current_student),
):
    """学生提交作业答案"""
    assignment = await Assignment.get_or_none(id=req.assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    
    # 检查是否已提交
    existing = await AssignmentSubmission.get_or_none(
        assignment=assignment, student=current_user
    )
    if existing and existing.status != "returned":
        raise HTTPException(status_code=400, detail="已提交过此作业")
    
    # 计算得分（客观题自动批改）
    score = 0.0
    feedback_parts = []
    total_questions = len(assignment.question_ids) if assignment.question_ids else 0
    
    if assignment.auto_grade and assignment.question_ids:
        per_score = assignment.total_score / max(total_questions, 1)
        correct_count = 0
        
        for qid in assignment.question_ids:
            q = await Question.get_or_none(id=qid)
            if q and str(qid) in req.answers:
                student_ans = req.answers[str(qid)].strip().upper()
                correct_ans = q.answer.strip().upper() if q.answer else ""
                if student_ans == correct_ans:
                    score += per_score
                    correct_count += 1
                else:
                    feedback_parts.append(f"第{qid}题错误，正确答案：{correct_ans}")
        
        accuracy = f"正确率 {correct_count}/{total_questions}"
        if correct_count == total_questions:
            feedback_parts.append("全部正确，表现优秀！")
        elif correct_count >= total_questions * 0.7:
            feedback_parts.append("整体表现良好，继续加油！")
        else:
            feedback_parts.append("部分题目需要加强练习，建议回顾相关知识点。")
    else:
        score = 0.0
        feedback_parts.append("作业已提交，等待教师批改。")
    
    # 创建或更新提交记录
    if existing:
        existing.answers = req.answers
        existing.score = score if assignment.auto_grade else None
        existing.status = "graded" if assignment.auto_grade else "submitted"
        existing.ai_feedback = "\n".join(feedback_parts) if assignment.auto_grade else ""
        existing.graded_at = datetime.now() if assignment.auto_grade else None
        await existing.save()
        submission = existing
    else:
        submission = await AssignmentSubmission.create(
            assignment=assignment,
            student=current_user,
            answers=req.answers,
            score=score if assignment.auto_grade else None,
            status="graded" if assignment.auto_grade else "submitted",
            ai_feedback="\n".join(feedback_parts) if assignment.auto_grade else "",
            graded_at=datetime.now() if assignment.auto_grade else None,
        )
    
    return {
        "submission_id": submission.id,
        "score": submission.score,
        "status": submission.status,
        "message": "作业提交成功" + (f"，自动批改得分：{score:.1f}分" if assignment.auto_grade else ""),
    }


# ========= 学生端班级管理模块 ==========

@router.get("/classes", summary="获取我的班级列表")
async def get_my_classes(current_user: User = Depends(get_current_student)):
    """获取学生已加入的所有班级"""
    memberships = await ClassMember.filter(user=current_user).prefetch_related("classroom", "classroom__teacher")
    
    classes = []
    for m in memberships:
        cr = m.classroom
        if not cr.is_active:
            continue
        # 统计班级人数
        member_count = await ClassMember.filter(classroom=cr).count()
        classes.append({
            "id": cr.id,
            "name": cr.name,
            "description": cr.description,
            "teacher_name": cr.teacher.real_name if cr.teacher else "",
            "member_count": member_count,
            "joined_at": m.joined_at.isoformat() if m.joined_at else None,
        })
    
    return {"classes": classes}


# ========= 模拟考试 =========

class ExamStartRequest(BaseModel):
    total_questions: int = 25
    time_limit_minutes: int = 45


@router.post("/exam/start", summary="开始模拟考试")
async def start_exam(
    req: ExamStartRequest,
    current_user: User = Depends(get_current_student),
):
    """
    随机组卷，创建模拟考试会话。
    从题库中随机抽取题目，涵盖10大考点。
    """
    import random

    # 按考点均匀分配题目
    questions_per_chapter = max(1, req.total_questions // 10)
    remaining = req.total_questions - questions_per_chapter * 10

    selected_questions = []

    for chapter in range(1, 11):
        # 获取该考点的题目（必须有答案）
        chapter_qs = await Question.filter(
            knowledge_point__chapter=chapter,
            is_active=True,
        ).exclude(answer="").exclude(answer=None).all()
        if not chapter_qs:
            # 如果该考点没有有答案的题目，跳过
            continue

        count = questions_per_chapter + (1 if chapter <= remaining else 0)
        sampled = random.sample(list(chapter_qs), min(count, len(chapter_qs)))
        selected_questions.extend(sampled)

    # 不足时从全部题库补充（必须有答案）
    if len(selected_questions) < req.total_questions:
        existing_ids = {q.id for q in selected_questions}
        extra_qs = await Question.filter(is_active=True).exclude(answer="").exclude(answer=None).exclude(id__in=existing_ids).order_by("?").limit(
            req.total_questions - len(selected_questions)
        ).all()
        selected_questions.extend(extra_qs)

    # 打乱顺序
    random.shuffle(selected_questions)

    # 创建练习会话（类型为 exam）
    session = await PracticeSession.create(
        student_id=current_user.id,
        session_type="exam",
        title="模拟考试",
        knowledge_points=[],
        total_questions=len(selected_questions),
        time_limit_minutes=req.time_limit_minutes,
        status="in_progress",
    )

    # 返回题目（不含答案）
    question_list = []
    for i, q in enumerate(selected_questions):
        question_list.append({
            "index": i + 1,
            "id": q.id,
            "q_type": q.q_type,
            "stem": q.stem,
            "options": normalize_options(q.options),
            "difficulty": q.difficulty,
        })

    return {
        "session_id": session.id,
        "title": session.title,
        "total_questions": len(question_list),
        "time_limit_minutes": req.time_limit_minutes,
        "questions": question_list,
    }


class ExamSubmitRequest(BaseModel):
    session_id: int
    answers: dict  # {question_id: answer}


@router.post("/exam/submit", summary="提交模拟考试")
async def submit_exam(
    req: ExamSubmitRequest,
    current_user: User = Depends(get_current_student),
):
    """
    提交考试答案，自动批改，返回成绩和排名。
    """
    session = await PracticeSession.get_or_none(id=req.session_id, student_id=current_user.id)
    if not session:
        raise HTTPException(status_code=404, detail="考试会话不存在")
    if session.status == "completed":
        raise HTTPException(status_code=400, detail="考试已提交，不能重复提交")

    correct_count = 0
    total_count = len(req.answers)
    results = []

    for q_id_str, student_answer in req.answers.items():
        q = await Question.get_or_none(id=int(q_id_str))
        if not q:
            continue

        is_correct = str(student_answer).strip().upper() == str(q.answer).strip().upper()
        if is_correct:
            correct_count += 1

        # 保存答案
        await PracticeAnswer.create(
            session_id=session.id,
            question_id=q.id,
            student_answer=str(student_answer),
            is_correct=is_correct,
            score=4 if is_correct else 0,  # 每题4分
        )

        results.append({
            "question_id": q.id,
            "student_answer": student_answer,
            "correct_answer": q.answer,
            "is_correct": is_correct,
            "analysis": q.analysis,
        })

    # 更新会话
    score = round(correct_count / max(total_count, 1) * 100, 1)
    session.answered_questions = total_count
    session.correct_count = correct_count
    session.score = score
    session.status = "completed"
    session.end_time = datetime.now()
    await session.save()

    # 计算班级排名
    rank_info = await _get_exam_rank(current_user.id, score)

    return {
        "session_id": session.id,
        "score": score,
        "correct_count": correct_count,
        "total_count": total_count,
        "rank": rank_info["rank"],
        "total_examinees": rank_info["total"],
        "results": results,
    }


async def _get_exam_rank(student_id: int, score: float) -> dict:
    """计算考试排名"""
    # 获取所有已完成的考试会话，按学生分组取最高分
    from tortoise.functions import Max

    all_exams = await PracticeSession.filter(
        session_type="exam",
        status="completed",
    ).group_by("student_id").annotate(
        best_score=Max("score"),
    ).values("student_id", "best_score")

    # 排序
    sorted_exams = sorted(all_exams, key=lambda x: -(x["best_score"] or 0))
    rank = len(sorted_exams)  # 默认最后一名
    for i, exam in enumerate(sorted_exams):
        if exam["student_id"] == student_id:
            rank = i + 1
            break

    return {"rank": rank, "total": max(len(sorted_exams), 1)}


@router.get("/exam/history", summary="获取考试历史")
async def get_exam_history(current_user: User = Depends(get_current_student)):
    """获取学生的模拟考试历史"""
    exams = await PracticeSession.filter(
        student_id=current_user.id,
        session_type="exam",
    ).order_by("-created_at").limit(20).values(
        "id", "title", "total_questions", "correct_count",
        "score", "status", "time_limit_minutes",
        "start_time", "end_time",
    )
    return {"exams": exams}


# ========= 错题本 =========

@router.get("/wrong-questions", summary="获取错题列表")
async def get_wrong_questions(
    chapter: int | None = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_student),
):
    """获取学生的错题列表，支持按考点筛选"""
    # 获取所有做错的答案记录
    wrong_sessions = await PracticeSession.filter(student_id=current_user.id).values("id")
    session_ids = [s["id"] for s in wrong_sessions]

    if not session_ids:
        return {"questions": [], "total": 0, "page": page}

    query = PracticeAnswer.filter(
        session_id__in=session_ids,
        is_correct=False,
    ).prefetch_related("question")

    # 按考点筛选
    if chapter:
        query = query.filter(question__knowledge_point__chapter=chapter)

    total = await query.count()
    wrong_answers = await query.order_by("-created_at").offset((page - 1) * page_size).limit(page_size)

    questions = []
    for wa in wrong_answers:
        q = wa.question
        if not q:
            continue
        kp = await q.knowledge_point if hasattr(q, 'knowledge_point') else None
        chapter_num = 0
        chapter_name = ""
        if kp:
            chapter_num = kp.chapter
            chapter_name = kp.chapter_name

        questions.append({
            "answer_id": wa.id,
            "question_id": q.id,
            "stem": q.stem,
            "options": normalize_options(q.options),
            "my_answer": wa.student_answer,
            "correct_answer": q.answer,
            "analysis": q.analysis,
            "difficulty": q.difficulty,
            "chapter": chapter_num,
            "chapter_name": chapter_name,
            "created_at": wa.created_at.isoformat() if wa.created_at else None,
        })

    return {"questions": questions, "total": total, "page": page, "page_size": page_size}


@router.get("/wrong-questions/stats", summary="获取错题统计")
async def get_wrong_question_stats(current_user: User = Depends(get_current_student)):
    """获取错题按考点分布统计"""
    wrong_sessions = await PracticeSession.filter(student_id=current_user.id).values("id")
    session_ids = [s["id"] for s in wrong_sessions]

    if not session_ids:
        return {"stats": []}

    wrong_answers = await PracticeAnswer.filter(
        session_id__in=session_ids,
        is_correct=False,
    ).prefetch_related("question")

    chapter_stats: dict[int, int] = {}
    for wa in wrong_answers:
        q = wa.question
        if not q:
            continue
        kp = await KnowledgePoint.get_or_none(id=q.knowledge_point_id) if q.knowledge_point_id else None
        ch = kp.chapter if kp else 0
        chapter_stats[ch] = chapter_stats.get(ch, 0) + 1

    result = []
    for ch in range(1, 11):
        result.append({
            "chapter": ch,
            "count": chapter_stats.get(ch, 0),
        })

    return {"stats": result, "total_wrong": sum(chapter_stats.values())}




