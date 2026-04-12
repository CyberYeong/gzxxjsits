"""
调度智能体 —— 系统唯一入口，负责请求路由、会话管理、负载均衡
基于 LangGraph StateGraph 实现
"""
from __future__ import annotations
import json
import time
import uuid
from typing import Annotated, TypedDict, Literal

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, Field
from loguru import logger

from app.services.llm_factory import get_llm, get_agent_llm
from app.core.config import settings


# ===================== 数据结构定义 =====================

class RoutingDecision(BaseModel):
    """路由决策结构化输出"""
    target_agent: Literal["learning", "teaching", "system", "dispatch"] = Field(
        description="目标智能体: learning=个性化学习, teaching=教学辅助, system=系统管理, dispatch=调度本身"
    )
    confidence_score: float = Field(description="路由置信度 0-1", ge=0.0, le=1.0)
    routing_reason: str = Field(description="路由决策理由")
    session_context: dict = Field(default_factory=dict, description="传递给下游的上下文")
    fallback_agent: str = Field(default="dispatch", description="备选智能体")


class DispatchState(TypedDict):
    """调度智能体状态"""
    messages: Annotated[list, add_messages]
    user_id: int
    user_role: str
    session_id: str
    request_type: str
    request_content: str
    routing_decision: RoutingDecision | None
    final_response: str
    agent_response: str
    error: str


# ===================== 系统提示词 =====================

DISPATCH_SYSTEM_PROMPT = """你是「高中信息技术智能辅导系统」的调度中枢神经。

## 你的职责
1. **唯一入口**：所有用户请求都经过你，你负责智能分派。
2. **请求路由**：根据用户角色和请求内容，将任务路由到合适的专业智能体。
3. **不介入业务**：你只做分发决策，不处理具体的教学/管理业务。

## 路由规则
- **student角色** → 默认路由到 `learning`（个性化学习智能体）
- **teacher角色** → 默认路由到 `teaching`（教学辅助智能体）
- **admin角色** → 默认路由到 `system`（系统管理智能体）
- 如果请求内容不明确，根据关键词判断：
  - 含"学习/练习/题目/知识点/考试/路径"等 → `learning`
  - 含"班级/作业/学情/报告/学生表现/备课"等 → `teaching`  
  - 含"用户/权限/系统/配置/监控/知识库"等 → `system`

## 输出格式
必须输出JSON格式的路由决策，包含：
- target_agent: 目标智能体
- confidence_score: 置信度(0-1)
- routing_reason: 理由(简洁中文)
- fallback_agent: 备选智能体

## 安全准则
- 拒绝与教学无关的请求
- 记录异常行为
- 不泄露系统内部配置
"""


# ===================== 工具函数 =====================

@tool
def route_decision(user_role: str, request_content: str, request_type: str = "") -> str:
    """
    根据用户角色和请求内容决定路由到哪个专业智能体。
    
    Args:
        user_role: 用户角色 (student/teacher/admin)
        request_content: 请求内容描述
        request_type: 请求类型（可选）
    
    Returns:
        JSON格式的路由决策
    """
    # 基于角色的默认路由
    role_map = {
        "student": "learning",
        "teacher": "teaching",
        "admin": "system",
    }
    
    default_agent = role_map.get(user_role, "learning")
    
    # 关键词路由覆盖
    learning_keywords = ["学习", "练习", "题目", "知识点", "考试", "路径", "答题", "解题", "作答"]
    teaching_keywords = ["班级", "作业", "学情", "报告", "学生表现", "备课", "成绩", "布置", "分析"]
    system_keywords = ["用户", "权限", "系统", "配置", "监控", "知识库", "管理", "审核", "日志"]
    
    target = default_agent
    reason = f"基于用户角色({user_role})的默认路由"
    
    if any(kw in request_content for kw in learning_keywords):
        target = "learning"
        reason = "请求包含学习相关关键词"
    elif any(kw in request_content for kw in teaching_keywords):
        target = "teaching"
        reason = "请求包含教学管理关键词"
    elif any(kw in request_content for kw in system_keywords):
        target = "system"
        reason = "请求包含系统管理关键词"
    
    return json.dumps({
        "target_agent": target,
        "confidence_score": 0.95,
        "routing_reason": reason,
        "fallback_agent": "dispatch",
    }, ensure_ascii=False)


@tool
def check_agent_health(agent_name: str) -> str:
    """
    检查专业智能体的健康状态。
    
    Args:
        agent_name: 智能体名称 (learning/teaching/system)
    
    Returns:
        健康状态JSON
    """
    # 实际生产中需HTTP探针，这里模拟
    return json.dumps({
        "agent": agent_name,
        "status": "healthy",
        "avg_response_ms": 150,
        "current_load": 0.3,
    }, ensure_ascii=False)


# ===================== 调度智能体图构建 =====================

class DispatchAgent:
    """调度智能体核心类"""

    def __init__(self):
        self.llm = get_agent_llm("dispatch")
        self.tools = [route_decision, check_agent_health]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.memory = MemorySaver()
        self.graph = self._build_graph()
        logger.info("调度智能体初始化完成")

    def _build_graph(self) -> any:
        """构建 LangGraph 状态图"""
        builder = StateGraph(DispatchState)

        # 添加节点
        builder.add_node("analyze_request", self._analyze_request)
        builder.add_node("router", self._router)
        builder.add_node("learning", self._call_learning_agent)
        builder.add_node("teaching", self._call_teaching_agent)
        builder.add_node("system", self._call_system_agent)
        builder.add_node("format_response", self._format_response)

        # 边定义
        builder.add_edge(START, "analyze_request")
        builder.add_edge("analyze_request", "router")
        builder.add_conditional_edges(
            "router",
            self._route_condition,
            {
                "learning": "learning",
                "teaching": "teaching",
                "system": "system",
                "dispatch": "format_response",
            }
        )
        builder.add_edge("learning", "format_response")
        builder.add_edge("teaching", "format_response")
        builder.add_edge("system", "format_response")
        builder.add_edge("format_response", END)

        return builder.compile(checkpointer=self.memory)

    async def _analyze_request(self, state: DispatchState) -> dict:
        """分析请求意图"""
        messages = [
            SystemMessage(content=DISPATCH_SYSTEM_PROMPT),
            HumanMessage(content=f"""
用户角色: {state['user_role']}
请求内容: {state['request_content']}
请求类型: {state.get('request_type', '')}

请分析并调用 route_decision 工具确定路由目标。
""")
        ]
        response = await self.llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    async def _router(self, state: DispatchState) -> dict:
        """执行路由决策"""
        last_message = state["messages"][-1]
        
        # 从工具调用结果或直接内容解析路由决策
        routing_decision = None
        
        # 检查是否有工具调用
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            for tool_call in last_message.tool_calls:
                if tool_call["name"] == "route_decision":
                    args = tool_call["args"]
                    result_str = route_decision.invoke(args)
                    result = json.loads(result_str)
                    routing_decision = RoutingDecision(**result, session_context={})
                    break
        
        # 如果没有工具调用，基于角色直接路由
        if routing_decision is None:
            role_map = {"student": "learning", "teacher": "teaching", "admin": "system"}
            target = role_map.get(state["user_role"], "learning")
            routing_decision = RoutingDecision(
                target_agent=target,
                confidence_score=0.9,
                routing_reason=f"基于角色 {state['user_role']} 直接路由",
                fallback_agent="dispatch",
            )
        
        logger.info(
            f"路由决策: {routing_decision.target_agent} "
            f"(置信度: {routing_decision.confidence_score:.2f}) - {routing_decision.routing_reason}"
        )
        return {"routing_decision": routing_decision}

    def _route_condition(self, state: DispatchState) -> str:
        """条件路由函数"""
        if state.get("routing_decision"):
            return state["routing_decision"].target_agent
        # 基于角色回退
        role_map = {"student": "learning", "teacher": "teaching", "admin": "system"}
        return role_map.get(state.get("user_role", ""), "learning")

    async def _call_learning_agent(self, state: DispatchState) -> dict:
        """调用个性化学习智能体（单例）"""
        from app.agents.learning_agent import get_learning_agent
        agent = get_learning_agent()
        response = await agent.handle(
            user_id=state["user_id"],
            user_role=state["user_role"],
            content=state["request_content"],
            session_id=state["session_id"],
        )
        return {"agent_response": response}

    async def _call_teaching_agent(self, state: DispatchState) -> dict:
        """调用教学辅助智能体（单例）"""
        from app.agents.teaching_agent import get_teaching_agent
        agent = get_teaching_agent()
        response = await agent.handle(
            user_id=state["user_id"],
            user_role=state["user_role"],
            content=state["request_content"],
            session_id=state["session_id"],
        )
        return {"agent_response": response}

    async def _call_system_agent(self, state: DispatchState) -> dict:
        """调用系统管理智能体（单例）"""
        from app.agents.system_agent import get_system_agent
        agent = get_system_agent()
        response = await agent.handle(
            user_id=state["user_id"],
            user_role=state["user_role"],
            content=state["request_content"],
            session_id=state["session_id"],
        )
        return {"agent_response": response}

    async def _format_response(self, state: DispatchState) -> dict:
        """格式化最终响应"""
        agent_resp = state.get("agent_response", "")
        routing = state.get("routing_decision")
        
        final = {
            "response": agent_resp,
            "agent": routing.target_agent if routing else "dispatch",
            "session_id": state["session_id"],
        }
        return {"final_response": json.dumps(final, ensure_ascii=False)}

    async def invoke(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str | None = None,
        request_type: str = "chat",
    ) -> dict:
        """
        统一调用入口
        
        Returns:
            {response, agent, session_id, routing_decision}
        """
        if not session_id:
            session_id = f"{user_id}_{int(time.time())}_{uuid.uuid4().hex[:8]}"

        initial_state: DispatchState = {
            "messages": [],
            "user_id": user_id,
            "user_role": user_role,
            "session_id": session_id,
            "request_type": request_type,
            "request_content": content,
            "routing_decision": None,
            "final_response": "",
            "agent_response": "",
            "error": "",
        }

        config = {"configurable": {"thread_id": session_id}}

        try:
            result = await self.graph.ainvoke(initial_state, config=config)
            final = json.loads(result.get("final_response", "{}"))
            routing = result.get("routing_decision")
            return {
                "response": final.get("response", ""),
                "agent": final.get("agent", "dispatch"),
                "session_id": session_id,
                "routing": {
                    "target": routing.target_agent if routing else "unknown",
                    "confidence": routing.confidence_score if routing else 0.0,
                    "reason": routing.routing_reason if routing else "",
                } if routing else {},
            }
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"调度智能体异常: {e}")
            return {
                "response": "系统处理请求时发生错误，请稍后重试。",
                "agent": "dispatch",
                "session_id": session_id,
                "error": str(e),
            }


# 全局单例
_dispatch_agent: DispatchAgent | None = None


def get_dispatch_agent() -> DispatchAgent:
    global _dispatch_agent
    if _dispatch_agent is None:
        _dispatch_agent = DispatchAgent()
    return _dispatch_agent
