"""AI Shopping Chatbot service backed by PostgreSQL ChatSession/ChatMessage and AIManager."""

import json
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from models.chat import ChatMessage, ChatSession
from models.user import User
from schemas.chat import (
    ChatComparisonSummary,
    ChatMessageResponse,
    ChatReplyResponse,
    ChatSendRequest,
    ChatSessionDetailResponse,
    ChatSessionSummary,
    RecommendationRequest,
    RecommendedProductItem,
)
from schemas.product import ProductSummaryResponse
from services.ai.ai_manager import AIManager, get_ai_manager
from services.ai.base import AIMessage, AIRequest
from services.ai.prompts import SHOPPING_SYSTEM_PROMPT
from services.ai.response_parser import extract_json_payload
from services.catalog_service import compare_products_by_ids, get_product_detail
from services.recommendation_service import (
    generate_recommendations,
    get_related_recommendations_for_product,
    infer_recommendation_type,
)

CHAT_REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {
            "type": "string",
            "description": "Helpful, concise shopping assistant response grounded strictly in provided catalog data.",
        },
        "comparison_notes": {
            "type": "string",
            "description": "Short comparison takeaway if multiple products were evaluated; empty if not applicable.",
        },
    },
    "required": ["reply"],
}


def _check_session_access(
    session: Optional[ChatSession],
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> ChatSession:
    """Enforce conversation existence and strict user or guest-cookie ownership."""
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    if session.user_id is not None:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required to access this conversation.",
            )
        if session.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this conversation.",
            )
    else:
        if not guest_session_id or not session.guest_session_id or session.guest_session_id != guest_session_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this guest conversation.",
            )
    return session


def list_conversations(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> List[ChatSessionSummary]:
    """List conversations strictly owned by the authenticated user or verified guest cookie."""
    if current_user is None and not guest_session_id:
        return []

    stmt = (
        select(ChatSession)
        .options(joinedload(ChatSession.messages))
        .order_by(desc(ChatSession.updated_at))
    )
    if current_user is not None:
        stmt = stmt.where(ChatSession.user_id == current_user.id)
    else:
        stmt = stmt.where(
            ChatSession.user_id.is_(None),
            ChatSession.guest_session_id == guest_session_id,
        )

    sessions = list(db.scalars(stmt).unique().all())
    return [
        ChatSessionSummary(
            id=s.id,
            user_id=s.user_id,
            title=s.title,
            message_count=len(s.messages),
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in sessions
    ]


def _hydrate_products_map(db: Session, product_ids: List[int]) -> dict[int, ProductSummaryResponse]:
    result: dict[int, ProductSummaryResponse] = {}
    for pid in set(product_ids):
        detail = get_product_detail(db, pid)
        if detail:
            result[pid] = ProductSummaryResponse(**detail.model_dump(exclude={"prices", "price_history"}))
    return result


def get_conversation_detail(
    db: Session,
    conversation_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> ChatSessionDetailResponse:
    """Return a single conversation and its ordered messages after ownership verification."""
    stmt = (
        select(ChatSession)
        .options(joinedload(ChatSession.messages))
        .where(ChatSession.id == conversation_id)
    )
    session = _check_session_access(
        db.scalars(stmt).unique().first(),
        current_user,
        guest_session_id=guest_session_id,
    )

    all_rec_ids = [
        pid for msg in session.messages for pid in (msg.recommended_product_ids_json or [])
    ]
    prod_map = _hydrate_products_map(db, all_rec_ids)

    msg_items = [
        ChatMessageResponse(
            id=m.id,
            session_id=m.session_id,
            role=m.role,
            content=m.content,
            recommended_product_ids=list(m.recommended_product_ids_json or []),
            recommended_products=[
                prod_map[pid] for pid in (m.recommended_product_ids_json or []) if pid in prod_map
            ],
            provider_used=m.provider_used,
            model_used=m.model_used,
            created_at=m.created_at,
        )
        for m in session.messages
    ]

    return ChatSessionDetailResponse(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=msg_items,
    )


def delete_conversation(
    db: Session,
    conversation_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> None:
    """Delete a conversation and cascade its messages after verifying ownership."""
    session = _check_session_access(
        db.get(ChatSession, conversation_id),
        current_user,
        guest_session_id=guest_session_id,
    )
    db.delete(session)
    db.flush()


def _last_referenced_product_ids(messages: List[ChatMessage]) -> List[int]:
    for msg in reversed(messages):
        ids = msg.recommended_product_ids_json or []
        if ids:
            return [int(i) for i in ids]
    return []


def handle_chat_turn(
    db: Session,
    payload: ChatSendRequest,
    current_user: Optional[User],
    ai_manager: Optional[AIManager] = None,
    guest_session_id: Optional[str] = None,
) -> ChatReplyResponse:
    """Process a user chat message with PostgreSQL history, factual product lookup, and AI reply."""
    mgr = ai_manager or get_ai_manager()
    user_text = payload.message.strip()
    if not user_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Chat message cannot be blank.",
        )

    if payload.conversation_id is not None:
        stmt = (
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .where(ChatSession.id == payload.conversation_id)
        )
        session = _check_session_access(
            db.scalars(stmt).unique().first(),
            current_user,
            guest_session_id=guest_session_id,
        )
    else:
        session = ChatSession(
            user_id=current_user.id if current_user else None,
            guest_session_id=None if current_user else guest_session_id,
            title=user_text[:72],
        )
        db.add(session)
        db.flush()
        db.refresh(session)

    prior_messages = list(session.messages or [])
    prior_product_ids = _last_referenced_product_ids(prior_messages)
    rec_type = infer_recommendation_type(user_text)

    # Retrieve factual recommendations from PostgreSQL catalog
    recommendations: List[RecommendedProductItem] = []
    if rec_type in ("similar", "alternative_brands") and prior_product_ids:
        related = get_related_recommendations_for_product(db, prior_product_ids[0], limit=4)
        if related:
            recommendations = (
                related.alternative_brands if rec_type == "alternative_brands" else related.similar_products
            )

    if not recommendations:
        rec_res = generate_recommendations(
            db,
            RecommendationRequest(
                recommendation_type=rec_type,
                query=user_text,
                product_id=prior_product_ids[0] if ("alternative" in user_text.lower() and prior_product_ids) else None,
                limit=4,
            ),
            ai_manager=None,  # Keep deterministic selection; single AI call happens below for conversational reply
            use_ai=False,
        )
        recommendations = rec_res.items

    # Follow-up question like "compare them" or "should I buy this or wait?" using prior context
    lower_q = user_text.lower()
    if not recommendations and prior_product_ids and any(
        k in lower_q for k in ("compare", "buy", "wait", "first", "second", "them", "these", "it")
    ):
        for pid in prior_product_ids[:4]:
            detail = get_product_detail(db, pid)
            if detail:
                summary = ProductSummaryResponse(**detail.model_dump(exclude={"prices", "price_history"}))
                recommendations.append(
                    RecommendedProductItem(
                        product=summary,
                        match_score=80.0,
                        reasons=[
                            f"Lowest price ₹{detail.lowest_price:,.0f} on {detail.lowest_store_name}"
                            if detail.lowest_price
                            else "Referenced from conversation history"
                        ],
                    )
                )

    rec_ids = [item.product.id for item in recommendations]
    comparison_summary: Optional[ChatComparisonSummary] = None
    if len(rec_ids) >= 2:
        cmp_data = compare_products_by_ids(db, rec_ids[:4])
        best_p = next((p for p in cmp_data.products if p.id == cmp_data.best_price_product_id), None)
        best_r = next((p for p in cmp_data.products if p.id == cmp_data.best_rating_product_id), None)
        comparison_summary = ChatComparisonSummary(
            compared_titles=[p.title for p in cmp_data.products],
            lowest_price_title=best_p.title if best_p else None,
            highest_rated_title=best_r.title if best_r else None,
            notes=(
                f"Lowest priced option is {best_p.title} (₹{best_p.lowest_price:,.0f}). "
                if best_p and best_p.lowest_price
                else ""
            )
            + (
                f"Highest rated is {best_r.title} ({best_r.rating}/5)."
                if best_r and best_r.rating
                else ""
            ),
        )

    # Build conversation context for AIManager
    ai_messages: List[AIMessage] = []
    for m in prior_messages[-8:]:
        ai_messages.append(AIMessage(role=m.role, content=m.content))

    context_payload = [
        {
            "id": item.product.id,
            "title": item.product.title,
            "brand": item.product.brand,
            "category": item.product.category,
            "lowest_price": item.product.lowest_price,
            "lowest_store": item.product.lowest_store_name,
            "rating": item.product.rating,
            "review_count": item.product.review_count,
            "specs": item.product.specs_json,
            "reasons": item.reasons,
            "limitations": item.limitations,
        }
        for item in recommendations
    ]

    grounded_user_prompt = (
        f"User Question: {user_text}\n\n"
        f"Verified SMART SHOP Database Products (use ONLY these facts):\n"
        f"{json.dumps(context_payload, ensure_ascii=False)}\n\n"
        f"Comparison Context: {comparison_summary.notes if comparison_summary else 'N/A'}\n"
        f"If the verified database list is empty or lacks a requested detail (e.g. exact historical price trend), "
        f"explicitly state that it could not be verified from the current database.\n"
        f"Respond strictly in JSON matching: {json.dumps(CHAT_REPLY_SCHEMA)}"
    )
    ai_messages.append(AIMessage(role="user", content=grounded_user_prompt))

    ai_res = mgr.generate(
        AIRequest(
            messages=ai_messages,
            system_instruction=SHOPPING_SYSTEM_PROMPT,
            response_schema=CHAT_REPLY_SCHEMA,
            max_tokens=850,
        ),
        preferred_provider=payload.preferred_provider,
    )

    notice: Optional[str] = None
    if ai_res.status == "connected":
        parsed_json = ai_res.parsed_json or extract_json_payload(ai_res.text)
        assistant_text = (parsed_json or {}).get("reply") or ai_res.text
        comp_notes = (parsed_json or {}).get("comparison_notes")
        if comp_notes and comparison_summary:
            comparison_summary.notes = str(comp_notes)
    else:
        notice = ai_res.error_reason
        if recommendations:
            top = recommendations[0].product
            assistant_text = (
                f"Based on verified SMART SHOP database records ({len(recommendations)} match(es)), "
                f"the top ranked option is **{top.title}** at ₹{top.lowest_price:,.0f} on {top.lowest_store_name} "
                f"(Rating: {top.rating or 'N/A'}/5). "
                f"Note: Live LLM reasoning is unavailable because AI API keys are not configured or reachable."
                if top.lowest_price
                else f"Found {len(recommendations)} catalog match(es), led by {top.title}."
            )
        else:
            assistant_text = (
                "No products in the current SMART SHOP database matched your specific filters, "
                "and no live AI provider credentials are configured to expand external reasoning."
            )

    # Persist both turns in PostgreSQL
    user_msg_row = ChatMessage(
        session_id=session.id,
        role="user",
        content=user_text,
        recommended_product_ids_json=[],
    )
    db.add(user_msg_row)
    db.flush()

    assistant_msg_row = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=assistant_text,
        recommended_product_ids_json=rec_ids,
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
    )
    db.add(assistant_msg_row)
    db.flush()
    db.refresh(user_msg_row)
    db.refresh(assistant_msg_row)

    prod_map = {item.product.id: item.product for item in recommendations}

    return ChatReplyResponse(
        conversation_id=session.id,
        conversation_title=session.title,
        user_message=ChatMessageResponse(
            id=user_msg_row.id,
            session_id=user_msg_row.session_id,
            role=user_msg_row.role,
            content=user_msg_row.content,
            recommended_product_ids=[],
            recommended_products=[],
            created_at=user_msg_row.created_at,
        ),
        assistant_message=ChatMessageResponse(
            id=assistant_msg_row.id,
            session_id=assistant_msg_row.session_id,
            role=assistant_msg_row.role,
            content=assistant_msg_row.content,
            recommended_product_ids=rec_ids,
            recommended_products=[prod_map[pid] for pid in rec_ids if pid in prod_map],
            provider_used=assistant_msg_row.provider_used,
            model_used=assistant_msg_row.model_used,
            created_at=assistant_msg_row.created_at,
        ),
        recommended_product_ids=rec_ids,
        recommendations=recommendations,
        comparison=comparison_summary,
        data_source="PostgreSQL Product Catalog",
        ai_status=ai_res.status,
        provider_used=ai_res.provider_used,
        model_used=ai_res.model_used,
        fallback_triggered=ai_res.fallback_triggered,
        notice=notice,
    )
