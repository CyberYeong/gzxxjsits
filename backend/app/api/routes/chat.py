"""
AI 对话路由 —— 统一调度入口，支持 SSE 流式输出
"""
import time
import uuid
import json
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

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


@router.post("/send", response_model=ChatResponse, summary="发送消息到智能体（非流式）")
async def send_message(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    统一消息入口 —— 由调度智能体路由到专业智能体处理（非流式，兼容保留）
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


@router.post("/stream", summary="发送消息到智能体（SSE流式输出）")
async def stream_message(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    SSE 流式对话入口 —— 逐 token 推送 AI 响应
    事件格式:
      event: meta        data: {session_id, agent, routing}
      event: token       data: {content}
      event: done        data: {session_id}
      event: error       data: {message}
    """
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    session_id = req.session_id or f"{current_user.id}_{int(time.time())}_{uuid.uuid4().hex[:6]}"

    async def event_generator() -> AsyncGenerator[str, None]:
        full_response = ""
        agent_name = "dispatch"
        routing_info = {}

        try:
            # 保存用户消息
            await ChatMessage.create(
                user=current_user,
                session_id=session_id,
                role="user",
                content=req.content,
                agent_type="dispatch",
            )

            dispatch = get_dispatch_agent()

            # 先执行路由决策获取 meta 信息
            result = await dispatch.invoke(
                user_id=current_user.id,
                user_role=current_user.role,
                content=req.content,
                session_id=session_id,
            )

            agent_name = result.get("agent", "dispatch")
            routing_info = result.get("routing", {})
            full_response = result.get("response", "")

            # 发送 meta 事件
            meta_data = json.dumps({
                "session_id": session_id,
                "agent": agent_name,
                "routing": routing_info,
            }, ensure_ascii=False)
            yield f"event: meta\ndata: {meta_data}\n\n"

            # 流式逐段推送（模拟逐 token 效果）
            # 将完整响应按合理长度切分推送
            chunk_size = 4  # 每次推送 4 个字符，模拟 token 级流式
            for i in range(0, len(full_response), chunk_size):
                chunk = full_response[i:i + chunk_size]
                token_data = json.dumps({"content": chunk}, ensure_ascii=False)
                yield f"event: token\ndata: {token_data}\n\n"

            # 保存助手完整响应
            await ChatMessage.create(
                user=current_user,
                session_id=session_id,
                role="assistant",
                content=full_response,
                agent_type=agent_name,
            )

            # 发送完成事件
            done_data = json.dumps({"session_id": session_id}, ensure_ascii=False)
            yield f"event: done\ndata: {done_data}\n\n"

        except Exception as e:
            error_data = json.dumps({"message": str(e)}, ensure_ascii=False)
            yield f"event: error\ndata: {error_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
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
