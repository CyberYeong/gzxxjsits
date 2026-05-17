"""
教学辅助智能体 —— 面向教师
功能：学情分析、作业管理、资源推荐、班级管理
"""
from __future__ import annotations
import json
from typing import Annotated, TypedDict, AsyncGenerator

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool
from loguru import logger

from app.services.llm_factory import get_llm, get_agent_llm


TEACHING_SYSTEM_PROMPT = """你是「高中信息技术智能辅导系统」的**教学辅助智能体**。

## 你的职责
1. **学情分析**：为教师提供班级和个人学情的深度分析报告
2. **作业管理**：辅助布置作业、自动批改、生成成绩统计
3. **资源推荐**：根据教学进度智能推荐教学资源
4. **班级管理**：协助管理班级信息、学生分组

## 教学支持原则
- 数据驱动：所有建议基于真实的学习数据
- 精准诊断：识别班级共性薄弱点和个体差异
- 减轻负担：自动化重复性工作，让教师专注于创造性教学
- 可执行建议：提供具体、可操作的教学改进建议

## 输出格式
- 学情报告：结构化JSON + 可视化数据
- 作业反馈：详细的批改结果和统计分析
- 资源推荐：带有理由的资源列表
"""


@tool
async def get_class_analytics(class_id: int, teacher_id: int) -> str:
    """
    获取班级学情分析数据。
    
    Args:
        class_id: 班级ID
        teacher_id: 教师ID
    
    Returns:
        JSON格式的班级学情报告
    """
    try:
        from app.models.user import ClassRoom, ClassMember, StudentProfile
        classroom = await ClassRoom.get_or_none(id=class_id, teacher_id=teacher_id)
        if not classroom:
            return json.dumps({"error": "班级不存在或无权访问"})
        
        # 获取班级成员
        members = await ClassMember.filter(classroom_id=class_id).prefetch_related("user")
        student_ids = [m.user_id for m in members]
        
        # 聚合学情数据
        profiles = await StudentProfile.filter(user_id__in=student_ids)
        
        if not profiles:
            return json.dumps({
                "class_id": class_id,
                "student_count": len(student_ids),
                "avg_score": 0,
                "weak_chapters": [],
                "score_distribution": {},
                "message": "暂无学情数据"
            })
        
        scores = [p.overall_score for p in profiles]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # 统计薄弱知识点
        all_weak = []
        for p in profiles:
            all_weak.extend(p.weak_points)
        weak_counter = {}
        for wp in all_weak:
            weak_counter[wp] = weak_counter.get(wp, 0) + 1
        weak_chapters = sorted(weak_counter.items(), key=lambda x: -x[1])[:5]
        
        # 分数段分布
        distribution = {"90-100": 0, "80-89": 0, "70-79": 0, "60-69": 0, "<60": 0}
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
                distribution["<60"] += 1
        
        return json.dumps({
            "class_id": class_id,
            "class_name": classroom.name,
            "student_count": len(student_ids),
            "avg_score": round(avg_score, 2),
            "max_score": max(scores) if scores else 0,
            "min_score": min(scores) if scores else 0,
            "weak_chapters": weak_chapters,
            "score_distribution": distribution,
        }, ensure_ascii=False)
    
    except Exception as e:
        logger.error(f"获取班级学情失败: {e}")
        return json.dumps({"error": str(e)})


@tool
async def auto_grade_assignment(assignment_id: int) -> str:
    """
    AI自动批改作业/考试。
    
    Args:
        assignment_id: 作业ID
    
    Returns:
        批改结果JSON
    """
    try:
        from app.models.assessment import Assignment, AssignmentSubmission
        from app.models.course import Question
        
        assignment = await Assignment.get_or_none(id=assignment_id)
        if not assignment:
            return json.dumps({"error": "作业不存在"})
        
        submissions = await AssignmentSubmission.filter(
            assignment_id=assignment_id,
            status="submitted"
        ).prefetch_related("student")
        
        graded_count = 0
        for submission in submissions:
            total_score = 0
            feedback_items = []
            
            for q_id_str, answer in submission.answers.items():
                q = await Question.get_or_none(id=int(q_id_str))
                if not q:
                    continue
                
                # 简单判题（客观题）
                is_correct = str(answer).strip().upper() == str(q.answer).strip().upper()
                q_score = (assignment.total_score / len(assignment.question_ids)) if is_correct else 0
                total_score += q_score
                feedback_items.append({
                    "question_id": q_id_str,
                    "is_correct": is_correct,
                    "score": q_score,
                    "correct_answer": q.answer,
                    "analysis": q.analysis,
                })
            
            submission.score = round(total_score, 2)
            submission.ai_feedback = json.dumps(feedback_items, ensure_ascii=False)
            submission.status = "graded"
            from datetime import datetime
            submission.graded_at = datetime.utcnow()
            await submission.save()
            graded_count += 1
        
        return json.dumps({
            "assignment_id": assignment_id,
            "graded_count": graded_count,
            "status": "completed"
        }, ensure_ascii=False)
    
    except Exception as e:
        logger.error(f"自动批改失败: {e}")
        return json.dumps({"error": str(e)})


@tool
async def recommend_resources(chapter: int, difficulty: int = 3) -> str:
    """
    根据教学进度推荐教学资源。
    
    Args:
        chapter: 考点编号 1-10
        difficulty: 难度偏好 1-5
    
    Returns:
        推荐资源列表JSON
    """
    try:
        from app.models.course import LearningResource, KnowledgePoint
        
        kps = await KnowledgePoint.filter(chapter=chapter)
        kp_ids = [kp.id for kp in kps]
        
        resources = await LearningResource.filter(
            knowledge_point_id__in=kp_ids,
            review_status="approved"
        ).limit(10)
        
        result = []
        for r in resources:
            result.append({
                "id": r.id,
                "title": r.title,
                "type": r.resource_type,
                "url": r.url,
                "download_count": r.download_count,
            })
        
        return json.dumps({
            "chapter": chapter,
            "resources": result,
            "count": len(result)
        }, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": str(e), "resources": []})


@tool
async def generate_class_report(class_id: int, teacher_id: int, report_type: str = "weekly") -> str:
    """
    生成班级学情报告。
    
    Args:
        class_id: 班级ID
        teacher_id: 教师ID
        report_type: 报告类型 weekly/monthly/unit
    
    Returns:
        AI生成的学情报告
    """
    analytics_str = await get_class_analytics.ainvoke({
        "class_id": class_id, "teacher_id": teacher_id
    })
    analytics = json.loads(analytics_str)
    
    if "error" in analytics:
        return analytics_str
    
    prompt = f"""请根据以下班级学情数据，生成一份专业的{report_type}学情分析报告：

班级名称：{analytics.get('class_name', '未知班级')}
学生人数：{analytics.get('student_count', 0)}
平均分：{analytics.get('avg_score', 0):.1f}
最高分：{analytics.get('max_score', 0):.1f}
最低分：{analytics.get('min_score', 0):.1f}
主要薄弱知识点：{analytics.get('weak_chapters', [])}
成绩分布：{analytics.get('score_distribution', {})}

请生成包含以下内容的报告：
1. 总体学情概述
2. 优秀学生亮点
3. 共性薄弱点分析
4. 教学建议（3-5条具体可操作建议）
5. 下阶段重点关注事项

语言专业、数据准确、建议具体可执行。"""
    
    llm = get_agent_llm("teaching")
    response = await llm.ainvoke(prompt)
    
    return json.dumps({
        "report_type": report_type,
        "analytics": analytics,
        "ai_report": response.content,
    }, ensure_ascii=False)


class TeachingAgent:
    """教学辅助智能体"""

    def __init__(self):
        self.llm = get_agent_llm("teaching")
        self.tools = [
            get_class_analytics,
            auto_grade_assignment,
            recommend_resources,
            generate_class_report,
        ]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        logger.info("教学辅助智能体初始化完成")

    async def handle(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> str:
        """处理教学请求"""
        # 加载历史上下文
        from app.agents.learning_agent import load_chat_history
        history = await load_chat_history(user_id, session_id)

        messages = [SystemMessage(content=TEACHING_SYSTEM_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
教师ID: {user_id}
教师请求: {content}

请根据请求提供专业的教学支持：
- 学情分析请求 → 使用 get_class_analytics 或 generate_class_report
- 批改作业请求 → 使用 auto_grade_assignment
- 资源推荐请求 → 使用 recommend_resources
- 其他问题 → 直接提供专业建议
"""))

        try:
            response = await self.llm_with_tools.ainvoke(messages)
            
            if hasattr(response, "tool_calls") and response.tool_calls:
                tool_results = []
                tool_map = {
                    "get_class_analytics": get_class_analytics,
                    "auto_grade_assignment": auto_grade_assignment,
                    "recommend_resources": recommend_resources,
                    "generate_class_report": generate_class_report,
                }
                
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    if tool_name in tool_map:
                        result = await tool_map[tool_name].ainvoke(tool_args)
                        tool_results.append(f"[{tool_name}]: {result}")
                
                messages.append(response)
                tool_results_text = "\n".join(tool_results)
                messages.append(HumanMessage(
                    content=f"工具结果：\n{tool_results_text}\n\n请基于数据给教师提供清晰的分析和建议。"
                ))
                final = await self.llm.ainvoke(messages)
                return final.content
            
            return response.content

        except Exception as e:
            logger.error(f"教学辅助智能体处理失败: {e}")
            return f"教学辅助服务暂时不可用，请稍后重试。\n（{str(e)}）"

    async def handle_stream(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> AsyncGenerator[str, None]:
        """流式处理教学请求 — 纯 LLM 流式输出，不绑定工具"""
        from app.agents.learning_agent import load_chat_history
        history = await load_chat_history(user_id, session_id)

        messages = [SystemMessage(content=TEACHING_SYSTEM_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
教师ID: {user_id}
教师请求: {content}

请基于你的专业知识直接回答，如需学情数据请建议教师使用对应的学情分析功能。
"""))

        try:
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

        except Exception as e:
            logger.error(f"教学辅助智能体流式处理失败: {e}")
            yield f"\n\n教学辅助服务暂时不可用。\n（{str(e)}）"


# 全局单例
_teaching_agent: TeachingAgent | None = None


def get_teaching_agent() -> TeachingAgent:
    """获取教学智能体单例"""
    global _teaching_agent
    if _teaching_agent is None:
        _teaching_agent = TeachingAgent()
    return _teaching_agent
