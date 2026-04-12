"""
学习路由 —— 学生端学习功能（增强版）
新增：学习地图API、学生端作业API
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime

from app.core.dependencies import get_current_user, get_current_student
from app.models.user import User, StudentProfile, ClassMember, ClassRoom
from app.models.learning import LearningPath, LearningRecord, PracticeSession, PracticeAnswer
from app.models.course import KnowledgePoint, Question
from app.models.assessment import Assignment, AssignmentSubmission

router = APIRouter(prefix="/learning", tags=["个性化学习"])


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
    """获取10大考点的完整学习地图：题库数量、练习统计、掌握情况"""
    profile = await StudentProfile.get_or_none(user_id=current_user.id)
    mastered = profile.mastered_points if profile else []
    weak = profile.weak_points if profile else []

    chapters = []
    for ch_num in range(1, 11):
        kps = await KnowledgePoint.filter(chapter=ch_num)
        kp_ids = [kp.id for kp in kps]
        
        # 题库统计
        q_count = await Question.filter(
            knowledge_point_id__in=kp_ids, is_active=True
        ).count() if kp_ids else 0
        
        # 练习统计
        sessions = await PracticeSession.filter(
            student=current_user,
            knowledge_points__overlap=kp_ids,
        ) if kp_ids else []
        
        total_practice = len(sessions)
        avg_score = 0.0
        total_answered = 0
        total_correct = 0
        
        for s in sessions:
            total_answered += s.answered_questions
            total_correct += s.correct_count
            if s.score > 0:
                avg_score += s.score
        
        avg_score = round(avg_score / total_practice, 1) if total_practice > 0 else 0
        correct_rate = round(total_correct / total_answered * 100, 1) if total_answered > 0 else 0
        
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
            "total_answered": total_answered,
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
    """获取10大考点及其知识点统计"""
    chapters = []
    for ch_num in range(1, 11):
        kps = await KnowledgePoint.filter(chapter=ch_num)
        q_count = 0
        for kp in kps:
            q_count += await Question.filter(knowledge_point_id=kp.id).count()
        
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
    
    # 从题库抽题（先精确匹配难度，不够则扩展）
    questions = await Question.filter(
        knowledge_point_id__in=kp_ids,
        difficulty=req.difficulty,
        is_active=True,
    ).limit(req.question_count)
    
    if len(questions) < req.question_count:
        extra = await Question.filter(
            knowledge_point_id__in=kp_ids,
            is_active=True,
        ).limit(req.question_count).exclude(id__in=[q.id for q in questions])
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
                "options": q.options,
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
                    "options": q.options,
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



