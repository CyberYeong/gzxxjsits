"""
调度智能体 —— 系统唯一入口，负责请求路由
优化：跳过LLM路由调用，直接关键词+角色匹配，响应速度提升50%+
"""
from __future__ import annotations
import json
import time
import uuid
from typing import TypedDict, Literal

from loguru import logger


# ===================== 路由逻辑 =====================

# 关键词路由表
LEARNING_KEYWORDS = ["学习", "练习", "题目", "知识点", "考试", "路径", "答题", "解题", "作答",
                      "二进制", "算法", "Python", "编程", "代码", "人工智能", "AI", "加密",
                      "物联网", "信息安全", "信息系统", "数据", "信息", "知识", "编码",
                      "采集", "分析", "第三方库", "pandas", "matplotlib", "numpy",
                      "薄弱", "进度", "复习", "错题", "刷题"]
TEACHING_KEYWORDS = ["班级", "作业", "学情", "报告", "学生表现", "备课", "成绩", "布置", "分析",
                     "批改", "教学", "出题", "组卷", "排名"]
SYSTEM_KEYWORDS = ["用户", "权限", "系统", "配置", "监控", "知识库", "管理", "审核", "日志",
                   "注册", "账号", "密码", "重置"]


def route_request(user_role: str, content: str) -> tuple[str, str, float]:
    """
    基于角色+关键词的路由决策（无LLM调用，毫秒级响应）
    
    Returns:
        (target_agent, reason, confidence)
    """
    # 1. 关键词匹配
    content_lower = content.lower()
    learning_hits = sum(1 for kw in LEARNING_KEYWORDS if kw in content_lower)
    teaching_hits = sum(1 for kw in TEACHING_KEYWORDS if kw in content_lower)
    system_hits = sum(1 for kw in SYSTEM_KEYWORDS if kw in content_lower)
    
    # 2. 如果关键词命中明确，直接路由
    max_hits = max(learning_hits, teaching_hits, system_hits)
    if max_hits >= 1:
        if learning_hits >= teaching_hits and learning_hits >= system_hits:
            return "learning", f"关键词匹配(学习:{learning_hits})", 0.95
        elif teaching_hits >= system_hits:
            return "teaching", f"关键词匹配(教学:{teaching_hits})", 0.95
        else:
            return "system", f"关键词匹配(系统:{system_hits})", 0.95
    
    # 3. 无关键词命中，基于角色默认路由
    role_map = {"student": "learning", "teacher": "teaching", "admin": "system"}
    target = role_map.get(user_role, "learning")
    return target, f"基于角色({user_role})默认路由", 0.9


# ===================== 调度智能体 =====================

class DispatchAgent:
    """调度智能体 —— 轻量路由，不做LLM调用"""

    async def invoke(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str | None = None,
    ) -> dict:
        """
        统一调用入口 — 直接路由到目标智能体，跳过LLM路由决策
        
        Returns:
            {response, agent, session_id, routing}
        """
        if not session_id:
            session_id = f"{user_id}_{int(time.time())}_{uuid.uuid4().hex[:8]}"

        # 1. 快速路由（毫秒级）
        target_agent, reason, confidence = route_request(user_role, content)
        logger.info(f"路由决策: {target_agent} (置信度:{confidence:.2f}) - {reason}")

        # 2. 调用目标智能体
        try:
            if target_agent == "learning":
                from app.agents.learning_agent import get_learning_agent
                agent = get_learning_agent()
                response = await agent.handle(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                )
            elif target_agent == "teaching":
                from app.agents.teaching_agent import get_teaching_agent
                agent = get_teaching_agent()
                response = await agent.handle(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                )
            elif target_agent == "system":
                from app.agents.system_agent import get_system_agent
                agent = get_system_agent()
                response = await agent.handle(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                )
            else:
                response = "您好！我是调度智能体，请问有什么可以帮助您的？"
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"智能体调用异常: {e}")
            response = f"系统处理请求时发生错误，请稍后重试。"

        return {
            "response": response,
            "agent": target_agent,
            "session_id": session_id,
            "routing": {
                "target": target_agent,
                "confidence": confidence,
                "reason": reason,
            },
        }

    async def invoke_stream(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str | None = None,
    ):
        """
        流式调用入口 — 真正的 token 级流式输出
        
        Yields:
            (event_type, data_dict) 元组
            event_type: "meta" | "token" | "done" | "error"
        """
        if not session_id:
            session_id = f"{user_id}_{int(time.time())}_{uuid.uuid4().hex[:8]}"

        # 1. 快速路由
        target_agent, reason, confidence = route_request(user_role, content)
        logger.info(f"[stream] 路由: {target_agent} - {reason}")

        # 2. 发送 meta 事件
        yield ("meta", {
            "session_id": session_id,
            "agent": target_agent,
            "routing": {"target": target_agent, "confidence": confidence, "reason": reason},
        })

        # 3. 流式调用目标智能体
        try:
            if target_agent == "learning":
                from app.agents.learning_agent import get_learning_agent
                agent = get_learning_agent()
                async for chunk in agent.handle_stream(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                ):
                    yield ("token", {"content": chunk})
            elif target_agent == "teaching":
                from app.agents.teaching_agent import get_teaching_agent
                agent = get_teaching_agent()
                async for chunk in agent.handle_stream(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                ):
                    yield ("token", {"content": chunk})
            elif target_agent == "system":
                from app.agents.system_agent import get_system_agent
                agent = get_system_agent()
                async for chunk in agent.handle_stream(
                    user_id=user_id, user_role=user_role,
                    content=content, session_id=session_id,
                ):
                    yield ("token", {"content": chunk})
            else:
                yield ("token", {"content": "您好！请问有什么可以帮助您的？"})
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"[stream] 智能体流式调用异常: {e}")
            yield ("error", {"message": str(e)})
            return

        # 4. 完成事件（携带 agent 信息，便于保存对话记录）
        yield ("done", {"session_id": session_id, "agent": target_agent})


# 全局单例
_dispatch_agent: DispatchAgent | None = None


def get_dispatch_agent() -> DispatchAgent:
    global _dispatch_agent
    if _dispatch_agent is None:
        _dispatch_agent = DispatchAgent()
    return _dispatch_agent
