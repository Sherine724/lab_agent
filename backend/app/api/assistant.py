from fastapi import APIRouter,Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.assistant import ChatRequest
from app.dependencies.auth import get_current_user
from app.services import agent_service

router=APIRouter(prefix="/assistant",tags=["对话助手"])

@router.post("/chat")
def chat(
    data:ChatRequest,
    current_user:User=Depends(get_current_user)):
    """对话助手（LangGraph agent）：模型自主决定调用哪些工具
    （检索知识库/查实验室/查我的预约/提交预约/取消预约），SSE协议流式推送。
    注意这里不注入db依赖：流式body在响应返回后才消费，
    session由各工具内部自开自关"""
    return StreamingResponse(
        agent_service.stream_agent_chat(data,current_user),
        media_type="text/event-stream"
    )
