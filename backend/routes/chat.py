"""AI Shopping Chatbot, Conversation History, and Product Recommendation routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from chatbot.chat_service import handle_copilot_chat
from chatbot.response_schema import ChatBotRequest, ChatBotResponse
from database.session import get_db
from models.user import User
from schemas.chat import (
    ChatReplyResponse,
    ChatSendRequest,
    ChatSessionDetailResponse,
    ChatSessionSummary,
    ProductRelatedRecommendationsResponse,
    RecommendationRequest,
    RecommendationResponse,
)
from schemas.common import MessageResponse
from services.ai.ai_manager import AIManager, get_ai_manager
from services.chatbot_service import (
    delete_conversation,
    get_conversation_detail,
    handle_chat_turn,
    list_conversations,
)
from services.recommendation_service import (
    generate_recommendations,
    get_related_recommendations_for_product,
)
from utils.rate_limit import enforce_rate_limit
from utils.security import (
    ensure_guest_session_cookie,
    extract_guest_session_id,
    get_optional_user,
)

router = APIRouter(prefix="/ai", tags=["AI Chatbot & Recommendations"])
public_chat_router = APIRouter(tags=["Shopping Copilot Chat"])


@public_chat_router.post("/chat", response_model=ChatBotResponse, dependencies=[Depends(enforce_rate_limit)])
def shopping_copilot_chat(
    payload: ChatBotRequest,
    db: Session = Depends(get_db),
):
    """Structured Shopping Copilot endpoint backed by Gemini and verified SMARTSHOP product data."""
    if not payload.message.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Message cannot be empty.",
        )
    return handle_copilot_chat(db=db, payload=payload)


@router.post("/chat", response_model=ChatReplyResponse, dependencies=[Depends(enforce_rate_limit)])
def chat_with_assistant(
    payload: ChatSendRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Send a shopping query to the AI assistant and persist the conversation in PostgreSQL."""
    guest_id = None
    if current_user is None:
        if payload.conversation_id is not None:
            guest_id = extract_guest_session_id(request)
        else:
            guest_id = ensure_guest_session_cookie(request, response)

    return handle_chat_turn(
        db=db,
        payload=payload,
        current_user=current_user,
        ai_manager=ai_manager,
        guest_session_id=guest_id,
    )


@router.get("/conversations", response_model=List[ChatSessionSummary])
def get_conversations(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """List conversations belonging strictly to the authenticated user or signed guest cookie."""
    guest_id = None
    if current_user is None:
        guest_id = ensure_guest_session_cookie(request, response)
    return list_conversations(db=db, current_user=current_user, guest_session_id=guest_id)


@router.get("/conversations/{conversation_id}", response_model=ChatSessionDetailResponse)
def get_conversation_by_id(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Fetch full conversation message history after validating user or guest-cookie ownership."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return get_conversation_detail(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.delete("/conversations/{conversation_id}", response_model=MessageResponse)
def remove_conversation(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Delete a conversation and its messages after validating user or guest-cookie ownership."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    delete_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message="Conversation deleted.")


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def get_ai_recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Generate ranked product recommendations with AI explanations grounded in PostgreSQL data."""
    return generate_recommendations(db=db, req=payload, ai_manager=ai_manager)


@router.get(
    "/recommendations/product/{product_id}",
    response_model=ProductRelatedRecommendationsResponse,
)
def get_product_related_recommendations(
    product_id: int,
    limit: int = Query(default=4, ge=1, le=8),
    db: Session = Depends(get_db),
):
    """Return similar products and alternative-brand suggestions for a product."""
    res = get_related_recommendations_for_product(db=db, product_id=product_id, limit=limit)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res
