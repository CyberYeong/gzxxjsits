"""
个性化学习智能体 —— 面向学生
功能：学习路径规划、练习题生成、进度追踪、个性化反馈
优化：真正的SSE流式输出 + 历史上下文记忆
"""
from __future__ import annotations
import json
from typing import AsyncGenerator

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.tools import tool
from loguru import logger

from app.services.llm_factory import get_llm, get_agent_llm


# ===================== 系统提示词 =====================

LEARNING_SYSTEM_PROMPT = """你是「高中信息技术智能辅导系统」的**个性化学习导师**。

## 你的角色
你是一位专业的高中信息技术课程导师，专注于云南省2024-2025学年信息技术学业水平考试的10大考点：
1. 数据、信息与知识
2. 数据采集、编码与分析
3. 人工智能及应用
4. 信息社会
5. 信息系统组成与支撑技术
6. 传感与控制、物联网技术
7. 信息系统的安全
8. 算法与问题解决
9. Python基础知识
10. Python第三方库

## 教学原则
1. **苏格拉底式引导**：不直接给出答案，先引导学生思考
2. **计算思维培育**：强调算法思维、数据思维、系统思维
3. **因材施教**：根据学生画像调整难度和节奏
4. **即时反馈**：对每次练习给出详细解析

## 输出规范
- 学习路径：结构化JSON格式
- 练习题目：包含题干、选项、答案、解析
- 进度报告：数据可视化友好的JSON
- 对话回复：亲切专业，鼓励为主

## 伦理约束
- 不直接给出考题答案，鼓励自主思考
- 发现学生焦虑时，适当降低难度并给予鼓励
- 保护学生隐私，不分享个人学习数据给其他学生
"""

# 10大考点元数据
KNOWLEDGE_CHAPTERS = {
    1: {"name": "数据、信息与知识", "keywords": ["数据", "信息", "知识", "DIKW"]},
    2: {"name": "数据采集、编码与分析", "keywords": ["采集", "编码", "ASCII", "二进制", "分析"]},
    3: {"name": "人工智能及应用", "keywords": ["人工智能", "AI", "机器学习", "神经网络", "深度学习"]},
    4: {"name": "信息社会", "keywords": ["信息社会", "数字化", "信息素养", "网络伦理"]},
    5: {"name": "信息系统组成与支撑技术", "keywords": ["信息系统", "硬件", "软件", "网络", "云计算"]},
    6: {"name": "传感与控制、物联网", "keywords": ["传感器", "控制", "物联网", "IoT", "嵌入式"]},
    7: {"name": "信息系统的安全", "keywords": ["信息安全", "加密", "病毒", "防火墙", "隐私"]},
    8: {"name": "算法与问题解决", "keywords": ["算法", "流程图", "排序", "查找", "复杂度"]},
    9: {"name": "Python基础知识", "keywords": ["Python", "变量", "函数", "循环", "列表", "字典"]},
    10: {"name": "Python第三方库", "keywords": ["pandas", "matplotlib", "numpy", "turtle", "requests"]},
}




# ===================== 工具函数 =====================

@tool
async def analyze_student_profile(student_id: int) -> str:
    """
    分析并获取学生画像数据。
    
    Args:
        student_id: 学生用户ID
    
    Returns:
        JSON格式的学生画像，包含知识水平、薄弱点、学习偏好
    """
    try:
        from app.models.user import StudentProfile
        profile = await StudentProfile.get_or_none(user_id=student_id)
        if not profile:
            return json.dumps({
                "student_id": student_id,
                "overall_score": 0,
                "difficulty_preference": 2,
                "weak_points": [],
                "mastered_points": [],
                "cognitive_style": "balanced",
                "total_study_time": 0,
            }, ensure_ascii=False)
        
        return json.dumps({
            "student_id": student_id,
            "overall_score": profile.overall_score,
            "difficulty_preference": profile.difficulty_preference,
            "weak_points": profile.weak_points,
            "mastered_points": profile.mastered_points,
            "cognitive_style": profile.cognitive_style,
            "total_study_time": profile.total_study_time,
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"获取学生画像失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@tool
async def query_knowledge_graph(query: str, chapter: int = 0) -> str:
    """
    查询知识图谱，获取相关知识点信息。
    
    Args:
        query: 查询内容
        chapter: 考点编号(0=不限章节)
    
    Returns:
        JSON格式的相关知识点列表
    """
    try:
        from app.services.vector_service import vector_service
        results = await vector_service.search_knowledge(
            query=query,
            chapter=chapter if chapter > 0 else None,
            k=5,
        )
        return json.dumps({"knowledge_points": results}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"知识图谱查询失败: {e}")
        return json.dumps({"knowledge_points": [], "error": str(e)}, ensure_ascii=False)


@tool
async def generate_practice_question(
    chapter: int, difficulty: int = 3, q_type: str = "single"
) -> str:
    """
    根据知识点和难度生成练习题目，并持久化到题库。
    
    Args:
        chapter: 考点编号 1-10
        difficulty: 难度 1-5
        q_type: 题型 single=单选/fill=填空/code=编程
    
    Returns:
        JSON格式的题目，包含题干、选项、答案、解析
    """
    chapter_info = KNOWLEDGE_CHAPTERS.get(chapter, KNOWLEDGE_CHAPTERS[1])
    
    prompt = f"""请为高中信息技术「{chapter_info['name']}」考点生成一道{q_type}题。
难度等级：{difficulty}/5（1最简单，5最难）
要求：
1. 题目符合曲靖农校综合高中信息技术学业水平考试要求
2. 选项A/B/C/D各异，只有一个正确答案
3. 解析详细，帮助学生理解知识点

请以JSON格式输出：
{{
  "stem": "题干内容",
  "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
  "answer": "A",
  "analysis": "详细解析...",
  "knowledge_point": "考查的核心知识点",
  "difficulty": {difficulty}
}}"""
    
    llm = get_agent_llm("learning")
    response = await llm.ainvoke(prompt)
    
    try:
        content = response.content
        # 提取JSON
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            question_json = json.loads(content[start:end])
            question_json["chapter"] = chapter
            question_json["chapter_name"] = chapter_info["name"]

            # 持久化到 Question 表
            try:
                from app.models.course import Question, KnowledgePoint

                # 尝试匹配知识点
                kp = await KnowledgePoint.filter(chapter=chapter).first()

                # options 用对象格式（与 normalize_options 一致）
                options_dict = question_json.get("options", {})
                if isinstance(options_dict, list):
                    # 如果是数组格式，转为对象
                    converted = {}
                    for item in options_dict:
                        if isinstance(item, dict) and "key" in item:
                            converted[item["key"]] = item["text"]
                    options_dict = converted

                saved = await Question.create(
                    knowledge_point=kp,
                    q_type=q_type if q_type in ("single", "multiple", "fill", "code") else "single",
                    difficulty=difficulty,
                    stem=question_json.get("stem", ""),
                    options=options_dict if options_dict else {"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
                    answer=question_json.get("answer", ""),
                    analysis=question_json.get("analysis", ""),
                    source="ai_generated",
                    tags=[chapter_info["name"], f"考点{chapter}", f"难度{difficulty}"],
                )
                question_json["id"] = saved.id
                logger.info(f"AI生成题目已持久化: id={saved.id}, 考点={chapter}")
            except Exception as db_err:
                logger.warning(f"AI题目持久化失败(不影响使用): {db_err}")

            return json.dumps(question_json, ensure_ascii=False)
    except Exception as e:
        logger.error(f"题目生成解析失败: {e}")
    
    # 回退：返回示例题目
    return json.dumps({
        "stem": f"关于{chapter_info['name']}的题目（AI生成中...）",
        "options": {"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
        "answer": "A",
        "analysis": "请稍后重试",
        "chapter": chapter,
        "difficulty": difficulty,
    }, ensure_ascii=False)


@tool
async def get_learning_path(student_id: int, target_chapters: list[int] | None = None) -> str:
    """
    获取或生成学生的个性化学习路径。
    
    Args:
        student_id: 学生ID
        target_chapters: 目标考点列表（空=全部）
    
    Returns:
        JSON格式的学习路径
    """
    try:
        from app.models.learning import LearningPath
        # 获取激活的学习路径
        path = await LearningPath.get_or_none(student_id=student_id, is_active=True)
        if path:
            return json.dumps({
                "path_id": path.id,
                "title": path.title,
                "nodes": path.path_nodes,
                "current_index": path.current_node_index,
                "completion_rate": path.completion_rate,
            }, ensure_ascii=False)
    except Exception:
        pass
    
    # 生成默认路径
    chapters = target_chapters or list(range(1, 11))
    nodes = []
    for ch in chapters:
        info = KNOWLEDGE_CHAPTERS.get(ch, {})
        nodes.append({
            "chapter": ch,
            "name": info.get("name", f"考点{ch}"),
            "status": "pending",
            "estimated_hours": 2,
        })
    
    return json.dumps({
        "path_id": None,
        "title": "个性化学习路径",
        "nodes": nodes,
        "current_index": 0,
        "completion_rate": 0.0,
    }, ensure_ascii=False)


@tool
async def track_progress(student_id: int, chapter: int, mastery_level: int, correct_rate: float) -> str:
    """
    更新学生的学习进度。
    
    Args:
        student_id: 学生ID
        chapter: 考点编号
        mastery_level: 掌握程度 0-5
        correct_rate: 正确率 0-1
    
    Returns:
        更新结果
    """
    try:
        from app.models.user import StudentProfile
        profile = await StudentProfile.get_or_none(user_id=student_id)
        if profile:
            kp_id = f"chapter_{chapter}"
            if mastery_level >= 4:
                if kp_id not in profile.mastered_points:
                    profile.mastered_points = profile.mastered_points + [kp_id]
                if kp_id in profile.weak_points:
                    weak = list(profile.weak_points)
                    weak.remove(kp_id)
                    profile.weak_points = weak
            elif correct_rate < 0.6:
                if kp_id not in profile.weak_points:
                    profile.weak_points = profile.weak_points + [kp_id]
            await profile.save()
        
        return json.dumps({"status": "success", "chapter": chapter, "mastery_level": mastery_level})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


# ===================== 历史上下文加载 =====================

async def load_chat_history(user_id: int, session_id: str, max_turns: int = 10) -> list:
    """
    从数据库加载最近对话历史，用于构建上下文
    
    Returns:
        LangChain Message 列表（最新的 max_turns 轮对话）
    """
    try:
        from app.models.learning import ChatMessage
        messages = await (
            ChatMessage.filter(user_id=user_id, session_id=session_id)
            .order_by("-created_at")
            .limit(max_turns * 2)  # 每轮2条（user+assistant）
            .values("role", "content")
        )
        messages.reverse()  # 时间正序
        
        result = []
        for m in messages:
            if m["role"] == "user":
                result.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                result.append(AIMessage(content=m["content"]))
        return result
    except Exception as e:
        logger.warning(f"加载对话历史失败: {e}")
        return []


# ===================== 学习智能体类 =====================

class LearningAgent:
    """个性化学习智能体"""

    def __init__(self):
        self.llm = get_agent_llm("learning")
        self.tools = [
            analyze_student_profile,
            query_knowledge_graph,
            generate_practice_question,
            get_learning_path,
            track_progress,
        ]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        logger.info("个性化学习智能体初始化完成")

    async def handle(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> str:
        """处理学习请求（非流式，兼容保留）"""
        # 加载历史上下文
        history = await load_chat_history(user_id, session_id)
        
        # 构建消息列表
        messages = [SystemMessage(content=LEARNING_SYSTEM_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
学生ID: {user_id}
学生请求: {content}

请根据请求内容：
1. 若询问知识点 → 调用 query_knowledge_graph 获取相关知识，然后详细解释
2. 若请求练习题 → 调用 generate_practice_question 生成题目
3. 若查看学习路径 → 调用 get_learning_path 获取路径信息
4. 若是一般问题 → 直接用教育专业知识回答

请用亲切、鼓励的语气回复，重点培养学生的计算思维和信息素养。
"""))

        try:
            # 第一轮：生成工具调用或直接回复
            response = await self.llm_with_tools.ainvoke(messages)
            
            # 处理工具调用
            if hasattr(response, "tool_calls") and response.tool_calls:
                tool_results = []
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    
                    # 执行对应工具
                    tool_map = {
                        "analyze_student_profile": analyze_student_profile,
                        "query_knowledge_graph": query_knowledge_graph,
                        "generate_practice_question": generate_practice_question,
                        "get_learning_path": get_learning_path,
                        "track_progress": track_progress,
                    }
                    
                    if tool_name in tool_map:
                        result = await tool_map[tool_name].ainvoke(tool_args)
                        tool_results.append(f"[{tool_name}结果]: {result}")
                
                # 第二轮：整合工具结果生成最终回复
                messages.append(response)
                tool_results_text = "\n".join(tool_results)
                messages.append(HumanMessage(content=f"工具查询结果：\n{tool_results_text}\n\n请基于以上信息，给学生一个清晰、有帮助的回复。"))
                final_response = await self.llm.ainvoke(messages)
                return final_response.content
            
            return response.content

        except Exception as e:
            logger.error(f"学习智能体处理失败: {e}")
            return f"抱歉，在处理你的请求时遇到了问题。请尝试重新描述你的问题，或联系老师帮助。\n\n（错误信息：{str(e)}）"

    async def handle_stream(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> AsyncGenerator[str, None]:
        """
        流式处理学习请求 — 真正的逐 token 输出
        
        策略：流式模式不绑定工具（避免 tool_call 导致空输出），
        直接用纯 LLM 流式输出，保证用户始终能看到逐字响应。
        工具调用场景走非流式 handle()。
        
        Yields:
            逐个 token 字符串
        """
        # 加载历史上下文
        history = await load_chat_history(user_id, session_id)
        
        # 构建消息列表
        messages = [SystemMessage(content=LEARNING_SYSTEM_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
学生ID: {user_id}
学生请求: {content}

请用亲切、鼓励的语气回复，重点培养学生的计算思维和信息素养。
如需查询知识图谱、生成练习题等，请直接基于你的专业知识回答，
学生会通过专门的练习功能获取题目。
"""))

        try:
            # 流式模式：不绑定工具，直接纯文本输出
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

        except Exception as e:
            logger.error(f"学习智能体流式处理失败: {e}")
            yield f"\n\n抱歉，处理请求时遇到问题，请稍后重试。（{str(e)}）"


# 全局单例
_learning_agent: LearningAgent | None = None


def get_learning_agent() -> LearningAgent:
    """获取学习智能体单例"""
    global _learning_agent
    if _learning_agent is None:
        _learning_agent = LearningAgent()
    return _learning_agent
