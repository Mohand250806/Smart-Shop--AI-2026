"""Google Gemini AI Copilot streaming chat and conversation management API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from database.session import get_db
from models.user import User
from schemas.common import MessageResponse
from schemas.copilot import (
    CopilotChatRequest,
    CopilotConversationDetail,
    CopilotConversationSummary,
    CopilotCreateConversationRequest,
    CopilotRenameConversationRequest,
)
from services.gemini_copilot_service import (
    create_conversation,
    delete_conversation,
    get_conversation_detail,
    list_conversations,
    rename_conversation,
    stream_copilot_chat,
)
from utils.rate_limit import enforce_rate_limit
from utils.security import (
    ensure_guest_session_cookie,
    extract_guest_session_id,
    get_optional_user,
)

router = APIRouter(prefix="/copilot", tags=["Gemini AI Copilot"])


@router.post("/chat", dependencies=[Depends(enforce_rate_limit)])
async def chat_with_copilot(
    payload: CopilotChatRequest,
    request: Request,
    response: Response,
    current_user: User | None = Depends(get_optional_user),
):
    """Execute real-time streaming AI Copilot chat turn using Google Gemini API."""
    user_prompt = payload.message.strip()
    if not user_prompt:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Message cannot be empty.",
        )

    guest_id = None
    if current_user is None:
        if payload.conversation_id is not None:
            guest_id = extract_guest_session_id(request)
        else:
            guest_id = ensure_guest_session_cookie(request, response)

    generator = stream_copilot_chat(
        user_message=user_prompt,
        conversation_id=payload.conversation_id,
        current_user=current_user,
        guest_session_id=guest_id,
        request=request,
        recent_context=payload.context,
    )

    return StreamingResponse(
        generator,
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=List[CopilotConversationSummary])
def get_copilot_conversations(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """List all Copilot conversation threads for current user or guest."""
    guest_id = None
    if current_user is None:
        guest_id = ensure_guest_session_cookie(request, response)
    return list_conversations(db=db, current_user=current_user, guest_session_id=guest_id)


@router.get("/conversations/{conversation_id}", response_model=CopilotConversationDetail)
def get_copilot_conversation_detail(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Fetch complete message history for a specific conversation."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return get_conversation_detail(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.post("/conversations", response_model=CopilotConversationDetail)
def create_new_copilot_conversation(
    payload: CopilotCreateConversationRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Create a new conversation session explicitly."""
    guest_id = None
    if current_user is None:
        guest_id = ensure_guest_session_cookie(request, response)
    return create_conversation(
        db=db,
        title=payload.title,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.patch("/conversations/{conversation_id}")
def rename_copilot_conversation(
    conversation_id: int,
    payload: CopilotRenameConversationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Rename a conversation thread title."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return rename_conversation(
        db=db,
        conversation_id=conversation_id,
        new_title=payload.title,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.delete("/conversations/{conversation_id}", response_model=MessageResponse)
def remove_copilot_conversation(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Delete a conversation thread and its messages."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    delete_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message="Conversation deleted successfully.")
