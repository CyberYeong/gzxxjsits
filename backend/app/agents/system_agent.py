"""
系统管理智能体 —— 面向管理员
功能：用户权限管理、知识库维护、系统监控、配置管理
"""
from __future__ import annotations
import json
from datetime import datetime
from typing import AsyncGenerator

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool
from loguru import logger

from app.services.llm_factory import get_llm, get_agent_llm


SYSTEM_MANAGEMENT_PROMPT = """你是「高中信息技术智能辅导系统」的**系统管理智能体**。

## 你的职责
1. **用户权限管理**：管理账户、角色、权限分配
2. **知识库维护**：教学资源管理、知识图谱更新、内容审核
3. **系统监控**：运行状态、性能指标、错误日志
4. **配置管理**：智能体参数、系统开关、基础配置

## 安全准则
- 所有操作必须记录审计日志
- 权限变更需要二次确认
- 敏感配置不得在日志中明文显示
- 批量删除操作需要特别确认
"""


@tool
async def get_system_stats() -> str:
    """获取系统运行统计数据"""
    try:
        from app.models.user import User
        from app.models.learning import ChatMessage, LearningRecord
        from app.models.course import Question, LearningResource
        
        user_count = await User.all().count()
        student_count = await User.filter(role="student").count()
        teacher_count = await User.filter(role="teacher").count()
        question_count = await Question.all().count()
        resource_count = await LearningResource.all().count()
        chat_count = await ChatMessage.all().count()
        
        return json.dumps({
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
            "system": {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
            }
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
async def manage_user(
    action: str,
    user_id: int | None = None,
    username: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    caller_role: str = "admin",
) -> str:
    """
    用户管理操作（仅管理员可用）。
    
    Args:
        action: 操作类型 list/get/update/disable/enable
        user_id: 目标用户ID
        username: 用户名（用于查询）
        role: 新角色
        is_active: 是否启用
        caller_role: 调用者角色（内部参数，用于权限校验）
    
    Returns:
        操作结果JSON
    """
    # 权限校验：只有管理员可以操作
    if caller_role != "admin":
        return json.dumps({"error": "权限不足：用户管理操作仅限管理员"}, ensure_ascii=False)

    try:
        from app.models.user import User
        
        if action == "list":
            users = await User.all().limit(50).values(
                "id", "username", "real_name", "role", "is_active", "created_at"
            )
            return json.dumps({"users": users, "count": len(users)}, ensure_ascii=False, default=str)
        
        elif action in ("get", "update", "disable", "enable"):
            user = await User.get_or_none(id=user_id)
            if not user:
                return json.dumps({"error": "用户不存在"})
            
            if action == "update":
                if role:
                    user.role = role
                if is_active is not None:
                    user.is_active = is_active
                await user.save()
                return json.dumps({"success": True, "user_id": user_id, "action": "updated"})
            
            elif action == "disable":
                user.is_active = False
                await user.save()
                return json.dumps({"success": True, "user_id": user_id, "action": "disabled"})
            
            elif action == "enable":
                user.is_active = True
                await user.save()
                return json.dumps({"success": True, "user_id": user_id, "action": "enabled"})
            
            else:
                return json.dumps({
                    "id": user.id,
                    "username": user.username,
                    "real_name": user.real_name,
                    "role": user.role,
                    "is_active": user.is_active,
                }, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
async def get_system_logs(limit: int = 50, action_filter: str = "") -> str:
    """
    获取系统操作日志。
    
    Args:
        limit: 获取条数
        action_filter: 操作类型过滤
    
    Returns:
        日志列表JSON
    """
    try:
        from app.models.system import SystemLog
        
        query = SystemLog.all().order_by("-created_at")
        if action_filter:
            query = query.filter(action__contains=action_filter)
        
        logs = await query.limit(limit).values(
            "id", "action", "resource", "status", "ip_address", "latency_ms", "created_at"
        )
        return json.dumps({"logs": logs, "count": len(logs)}, ensure_ascii=False, default=str)
    
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
async def update_agent_config(
    agent_name: str,
    temperature: float | None = None,
    max_tokens: int | None = None,
    system_prompt: str | None = None,
    is_enabled: bool | None = None,
) -> str:
    """
    更新智能体配置参数。
    
    Args:
        agent_name: 智能体名称 dispatch/learning/teaching/system
        temperature: 温度系数 0-1
        max_tokens: 最大Token数
        system_prompt: 系统提示词
        is_enabled: 是否启用
    
    Returns:
        更新结果
    """
    try:
        from app.models.system import AgentConfig
        
        config, created = await AgentConfig.get_or_create(
            agent_name=agent_name,
            defaults={
                "model_name": "qwen3:30b",
                "temperature": 0.5,
                "max_tokens": 2048,
            }
        )
        
        if temperature is not None:
            config.temperature = temperature
        if max_tokens is not None:
            config.max_tokens = max_tokens
        if system_prompt is not None:
            config.system_prompt = system_prompt
        if is_enabled is not None:
            config.is_enabled = is_enabled
        
        await config.save()
        
        return json.dumps({
            "success": True,
            "agent_name": agent_name,
            "config": {
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
                "is_enabled": config.is_enabled,
            }
        }, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": str(e)})


class SystemManagementAgent:
    """系统管理智能体"""

    def __init__(self):
        self.llm = get_agent_llm("system")
        self.tools = [
            get_system_stats,
            manage_user,
            get_system_logs,
            update_agent_config,
        ]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        logger.info("系统管理智能体初始化完成")

    async def handle(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> str:
        """处理管理请求"""
        # 加载历史上下文
        from app.agents.learning_agent import load_chat_history
        history = await load_chat_history(user_id, session_id)

        messages = [SystemMessage(content=SYSTEM_MANAGEMENT_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
管理员ID: {user_id}
管理请求: {content}

请根据请求提供管理支持，必要时调用相关工具。
"""))

        try:
            response = await self.llm_with_tools.ainvoke(messages)
            
            if hasattr(response, "tool_calls") and response.tool_calls:
                tool_results = []
                tool_map = {
                    "get_system_stats": get_system_stats,
                    "manage_user": manage_user,
                    "get_system_logs": get_system_logs,
                    "update_agent_config": update_agent_config,
                }
                
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    # 注入调用者角色，确保权限校验
                    if tool_name == "manage_user" and "caller_role" not in tool_args:
                        tool_args["caller_role"] = user_role
                    if tool_name in tool_map:
                        result = await tool_map[tool_name].ainvoke(tool_args)
                        tool_results.append(f"[{tool_name}]: {result}")
                
                messages.append(response)
                tool_results_text = "\n".join(tool_results)
                messages.append(HumanMessage(
                    content=f"操作结果：\n{tool_results_text}\n\n请为管理员提供简洁清晰的结果说明。"
                ))
                final = await self.llm.ainvoke(messages)
                return final.content
            
            return response.content

        except Exception as e:
            logger.error(f"系统管理智能体处理失败: {e}")
            return f"系统管理服务暂时不可用。\n（{str(e)}）"

    async def handle_stream(
        self,
        user_id: int,
        user_role: str,
        content: str,
        session_id: str,
    ) -> AsyncGenerator[str, None]:
        """流式处理管理请求 — 纯 LLM 流式输出，不绑定工具"""
        from app.agents.learning_agent import load_chat_history
        history = await load_chat_history(user_id, session_id)

        messages = [SystemMessage(content=SYSTEM_MANAGEMENT_PROMPT)]
        messages.extend(history)
        messages.append(HumanMessage(content=f"""
管理员ID: {user_id}
管理请求: {content}

请基于你的专业知识直接回答。如需执行用户管理、系统配置等操作，请建议管理员使用对应的系统管理功能。
"""))

        try:
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

        except Exception as e:
            logger.error(f"系统管理智能体流式处理失败: {e}")
            yield f"\n\n系统管理服务暂时不可用。\n（{str(e)}）"


# 全局单例
_system_agent: SystemManagementAgent | None = None


def get_system_agent() -> SystemManagementAgent:
    """获取系统管理智能体单例"""
    global _system_agent
    if _system_agent is None:
        _system_agent = SystemManagementAgent()
    return _system_agent
