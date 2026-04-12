"""
AI 对话路由 —— 统一调度入口
"""
import time
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json

from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.learning import ChatMessage
from app.agents.dispatch_agent import get_dispatch_agent

router = APIRouter(prefix="/chat", tags=["AI对话"])


class ChatRequest(BaseModel):
    content: str
    session_id: str | None = None
    agent_hint: str | None = None  # 可选：直接指定目标智能体


class ChatResponse(BaseModel):
    response: str
    agent: str
    session_id: str
    routing: dict = {}


@router.post("/send", response_model=ChatResponse, summary="发送消息到智能体")
async def send_message(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    统一消息入口 —— 由调度智能体路由到专业智能体处理
    """
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="消息内容不能为空")
    
    session_id = req.session_id or f"{current_user.id}_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    
    dispatch = get_dispatch_agent()
    result = await dispatch.invoke(
        user_id=current_user.id,
        user_role=current_user.role,
        content=req.content,
        session_id=session_id,
    )
    
    # 异步保存对话记录
    await ChatMessage.create(
        user=current_user,
        session_id=session_id,
        role="user",
        content=req.content,
        agent_type=result.get("agent", "dispatch"),
    )
    await ChatMessage.create(
        user=current_user,
        session_id=session_id,
        role="assistant",
        content=result.get("response", ""),
        agent_type=result.get("agent", "dispatch"),
    )
    
    return ChatResponse(
        response=result.get("response", ""),
        agent=result.get("agent", "dispatch"),
        session_id=session_id,
        routing=result.get("routing", {}),
    )


@router.get("/history", summary="获取对话历史")
async def get_chat_history(
    session_id: str | None = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的对话历史"""
    query = ChatMessage.filter(user=current_user).order_by("-created_at")
    if session_id:
        query = query.filter(session_id=session_id)
    
    messages = await query.limit(limit).values(
        "id", "session_id", "role", "content", "agent_type", "created_at"
    )
    messages.reverse()  # 时间正序
    
    return {"messages": messages, "count": len(messages)}


@router.get("/sessions", summary="获取会话列表")
async def get_sessions(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
):
    """获取用户历史会话列表"""
    # 按session_id分组获取最新消息
    from tortoise.functions import Max, Count
    sessions_raw = (
        await ChatMessage.filter(user=current_user)
        .group_by("session_id")
        .annotate(
            last_time=Max("created_at"),
            msg_count=Count("id"),
        )
        .order_by("-last_time")
        .limit(limit)
        .values("session_id", "last_time", "msg_count")
    )
    return {"sessions": sessions_raw}
