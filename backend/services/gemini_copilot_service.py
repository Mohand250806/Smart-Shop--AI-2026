"""Google Gemini AI Copilot Service for SMARTSHOP AI.

Dedicated streaming AI Copilot integration powered exclusively by the official Google GenAI SDK.
Delivers real-time progressive token streaming via Server-Sent Events, multi-conversation management,
stop-generation handling, and grounded conversational intelligence.
"""

import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import AsyncGenerator, List, Optional
from fastapi import HTTPException, Request, status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from config.settings import Settings, get_settings
from database.session import SessionLocal
from models.chat import ChatMessage, ChatSession
from models.user import User

logger = logging.getLogger("smart_shop.copilot.gemini")

COPILOT_SYSTEM_PROMPT = """You are the SmartShop AI Copilot, a premium, intelligent AI assistant inside the SMARTSHOP AI platform.
You are inspired by the conversational excellence, clarity, depth, and intelligence of Gemini and ChatGPT.

Your Core Capabilities:
1. Shopping & Product Decisions: Help users discover the best products, evaluate trade-offs, compare specifications, and make budget-conscious buying decisions.
2. Technology & Hardware Deep Dives: Explain complex tech concepts, specs (processors, display technology, battery life, camera sensors), and architecture in simple, accessible language.
3. General Knowledge & Research: Assist with calculations, study questions, summaries, and general inquiries with academic-grade clarity.
4. Writing & Planning: Draft product comparisons, purchase pros-and-cons lists, gift recommendations, and structured checklists.

Guidelines & Style:
- Clear, friendly, insightful, and concise by default.
- Provide thorough, detailed explanations when the user asks for deep dives, comparisons, or analysis.
- Format responses cleanly using GitHub-flavored Markdown:
  * Use clear headings (##, ###) for sections.
  * Use bullet points and numbered lists for readability.
  * Use clean Markdown tables for side-by-side product comparisons.
  * Use fenced code blocks with language identifiers when sharing code or technical configs.
  * Highlight key metrics and model names with **bold text**.
- Integrity & Grounding:
  * Do not invent or hallucinate live product prices, discounts, customer ratings, or in-stock availability.
  * When asked about real-time store prices or inventory, advise the user to check verified SmartShop live store comparisons or search listings.
  * Never claim to have verified live price cuts unless verified by the system.
"""


def _generate_clean_title(message_text: str) -> str:
    """Generate a clean, concise conversation title from the first prompt."""
    cleaned = " ".join(message_text.strip().split())
    if not cleaned:
        return "New Chat"
    if len(cleaned) <= 42:
        return cleaned
    return cleaned[:39].rstrip(" ,.-!?") + "..."


def get_gemini_client(settings: Optional[Settings] = None) -> genai.Client:
    """Instantiate the Google GenAI client with backend configuration."""
    cfg = settings or get_settings()
    api_key = cfg.gemini_api_key.strip()
    return genai.Client(
        api_key=api_key or "gemini-placeholder",
        http_options=genai_types.HttpOptions(timeout=15000),
    )


def check_session_ownership(
    session: Optional[ChatSession],
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> ChatSession:
    """Ensure conversation existence and strict user or guest-cookie access permissions."""
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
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
        if session.guest_session_id and guest_session_id and session.guest_session_id != guest_session_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this guest conversation.",
            )
    return session


def list_conversations(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> List[dict]:
    """Retrieve all conversations for the active user or guest session."""
    stmt = (
        select(ChatSession)
        .options(joinedload(ChatSession.messages))
        .order_by(desc(ChatSession.updated_at))
    )
    if current_user is not None:
        stmt = stmt.where(ChatSession.user_id == current_user.id)
    elif guest_session_id:
        stmt = stmt.where(
            ChatSession.user_id.is_(None),
            (ChatSession.guest_session_id == guest_session_id) | (ChatSession.guest_session_id.is_(None)),
        )
    else:
        stmt = stmt.where(ChatSession.user_id.is_(None))

    sessions = list(db.scalars(stmt).unique().all())
    results = []
    for s in sessions:
        msgs = s.messages or []
        last_msg = msgs[-1].content if msgs else ""
        results.append(
            {
                "id": s.id,
                "title": s.title,
                "created_at": s.created_at.isoformat(),
                "updated_at": s.updated_at.isoformat(),
                "message_count": len(msgs),
                "last_message": last_msg[:120] if last_msg else "",
            }
        )
    return results


def get_conversation_detail(
    db: Session,
    conversation_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> dict:
    """Fetch complete conversation record and chronological message log."""
    session = (
        db.query(ChatSession)
        .options(joinedload(ChatSession.messages))
        .filter(ChatSession.id == conversation_id)
        .first()
    )
    session = check_session_ownership(session, current_user, guest_session_id)

    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "provider_used": m.provider_used or "gemini",
                "model_used": m.model_used or "",
                "created_at": m.created_at.isoformat(),
            }
            for m in (session.messages or [])
        ],
    }


def create_conversation(
    db: Session,
    title: Optional[str],
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> dict:
    """Explicitly create a new conversation thread."""
    session = ChatSession(
        user_id=current_user.id if current_user else None,
        guest_session_id=guest_session_id if current_user is None else None,
        title=(title or "New Chat").strip()[:180],
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "messages": [],
    }


def rename_conversation(
    db: Session,
    conversation_id: int,
    new_title: str,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> dict:
    """Rename an existing conversation thread."""
    session = db.query(ChatSession).filter(ChatSession.id == conversation_id).first()
    session = check_session_ownership(session, current_user, guest_session_id)

    clean_title = (new_title or "New Chat").strip()[:180]
    session.title = clean_title
    session.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)

    return {
        "id": session.id,
        "title": session.title,
        "updated_at": session.updated_at.isoformat(),
    }


def delete_conversation(
    db: Session,
    conversation_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str] = None,
) -> None:
    """Delete a conversation thread and its associated message history."""
    session = db.query(ChatSession).filter(ChatSession.id == conversation_id).first()
    session = check_session_ownership(session, current_user, guest_session_id)
    db.delete(session)
    db.commit()


async def stream_copilot_chat(
    user_message: str,
    conversation_id: Optional[int],
    current_user: Optional[User],
    guest_session_id: Optional[str],
    request: Request,
    recent_context: Optional[List[dict]] = None,
) -> AsyncGenerator[str, None]:
    """Execute streaming AI response via the official Google Gemini API using Server-Sent Events.

    Yields JSON-formatted SSE frames:
    - {"type": "meta", "conversation_id": ..., "title": ..., "model": ..., "provider": "gemini"}
    - {"type": "chunk", "text": ...}
    - {"type": "done", "conversation_id": ..., "full_text": ..., "aborted": ...}
    - {"type": "error", "error": ...}
    """
    settings = get_settings()
    configured_model = (
        getattr(settings, "gemini_chat_model", "")
        or settings.gemini_model
        or "gemini-3.5-flash-lite"
    ).strip()

    # Verify session or initialize a new conversation in PostgreSQL
    with SessionLocal() as db:
        if conversation_id is not None:
            session = db.query(ChatSession).filter(ChatSession.id == conversation_id).first()
            session = check_session_ownership(session, current_user, guest_session_id)
            conv_id = session.id
            conv_title = session.title
        else:
            conv_title = _generate_clean_title(user_message)
            session = ChatSession(
                user_id=current_user.id if current_user else None,
                guest_session_id=guest_session_id if current_user is None else None,
                title=conv_title,
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            conv_id = session.id

        # Persist user message
        user_msg_record = ChatMessage(
            session_id=conv_id,
            role="user",
            content=user_message,
            provider_used="user",
            model_used="",
            recommended_product_ids_json=[],
        )
        db.add(user_msg_record)
        session.updated_at = datetime.now(timezone.utc)
        db.commit()

        # Build context from previous conversation history (last 10 turns)
        history_msgs = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == conv_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

    # Initial candidate models to attempt (with automatic graceful fallback on temporary 503 high demand)
    candidate_models = [configured_model, "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]
    seen = set()
    ordered_candidates = [m for m in candidate_models if not (m in seen or seen.add(m))]
    active_model = ordered_candidates[0]

    # Emit initial metadata frame to frontend immediately
    meta_payload = {
        "type": "meta",
        "conversation_id": conv_id,
        "title": conv_title,
        "model": active_model,
        "provider": "gemini",
    }
    yield f"data: {json.dumps(meta_payload)}\n\n"

    # Pre-check API Key configuration
    if not settings.gemini_api_key.strip():
        err_msg = (
            "Gemini API key is not configured. Please ensure GEMINI_API_KEY is configured in your backend/.env "
            "to activate the AI Copilot."
        )
        logger.warning("Copilot chat invoked without GEMINI_API_KEY configured.")
        with SessionLocal() as db:
            asst_record = ChatMessage(
                session_id=conv_id,
                role="assistant",
                content=err_msg,
                provider_used="gemini",
                model_used=active_model,
                recommended_product_ids_json=[],
            )
            db.add(asst_record)
            db.commit()

        yield f"data: {json.dumps({'type': 'error', 'error': err_msg})}\n\n"
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv_id, 'full_text': err_msg, 'aborted': False})}\n\n"
        return

    # Construct conversation contents for Gemini Interactions API
    prior_turns = [m for m in history_msgs if m.id != user_msg_record.id][-10:]
    gemini_contents = []
    for m in prior_turns:
        if m.role in ("user", "assistant"):
            role_label = "user" if m.role == "user" else "model"
            gemini_contents.append(
                genai_types.Content(
                    role=role_label,
                    parts=[genai_types.Part.from_text(text=m.content)],
                )
            )

    gemini_contents.append(
        genai_types.Content(
            role="user",
            parts=[genai_types.Part.from_text(text=user_message)],
        )
    )

    client = get_gemini_client(settings)
    config = genai_types.GenerateContentConfig(
        system_instruction=COPILOT_SYSTEM_PROMPT,
        temperature=0.7,
    )

    accumulated_text = ""
    aborted_by_client = False
    stream_successful = False
    last_error_detail = ""

    for target_model in ordered_candidates:
        if aborted_by_client:
            break
        try:
            logger.info("Opening Gemini stream (model=%s) for conversation %s", target_model, conv_id)
            active_model = target_model

            stream = await client.aio.models.generate_content_stream(
                model=target_model,
                contents=gemini_contents,
                config=config,
            )

            async for chunk in stream:
                if await request.is_disconnected():
                    logger.info("Client disconnected / stopped generation for conversation %s", conv_id)
                    aborted_by_client = True
                    break

                text_piece = chunk.text or ""
                if text_piece:
                    accumulated_text += text_piece
                    yield f"data: {json.dumps({'type': 'chunk', 'text': text_piece})}\n\n"

            stream_successful = True
            break

        except genai_errors.ClientError as client_err:
            last_error_detail = str(client_err)
            logger.warning("Gemini ClientError on %s: %s", target_model, client_err)
            if "not found" in last_error_detail.lower():
                # Model unavailable to user, try next candidate
                continue
            if "api key" in last_error_detail.lower() or "permission" in last_error_detail.lower():
                err_msg = "Invalid Gemini API key or credentials. Please verify GEMINI_API_KEY in backend/.env."
                yield f"data: {json.dumps({'type': 'error', 'error': err_msg})}\n\n"
                accumulated_text = err_msg
                break
            # Other 4xx errors
            err_msg = f"Gemini request error: {client_err.message if hasattr(client_err, 'message') else str(client_err)[:120]}"
            yield f"data: {json.dumps({'type': 'error', 'error': err_msg})}\n\n"
            accumulated_text = err_msg
            break

        except genai_errors.ServerError as server_err:
            last_error_detail = str(server_err)
            logger.warning("Gemini ServerError on %s: %s. Trying fallback candidate.", target_model, server_err)
            # Temporary 503 spike, try next candidate in list
            continue

        except asyncio.CancelledError:
            logger.info("Asyncio task cancelled for conversation %s", conv_id)
            aborted_by_client = True
            break

        except Exception as exc:
            last_error_detail = f"{type(exc).__name__}: {exc}"
            logger.exception("Unexpected error on Gemini model %s: %s", target_model, exc)
            continue

    if not stream_successful and not aborted_by_client and not accumulated_text:
        err_msg = (
            "Gemini API is temporarily experiencing high traffic or network latency. "
            "Please try sending your message again in a moment."
        )
        yield f"data: {json.dumps({'type': 'error', 'error': err_msg})}\n\n"
        accumulated_text = err_msg

    # Persist assistant message to PostgreSQL database (preserving text even if generation stopped early)
    if accumulated_text.strip():
        try:
            with SessionLocal() as db:
                asst_record = ChatMessage(
                    session_id=conv_id,
                    role="assistant",
                    content=accumulated_text,
                    provider_used="gemini",
                    model_used=active_model,
                    recommended_product_ids_json=[],
                )
                db.add(asst_record)
                s_rec = db.query(ChatSession).filter(ChatSession.id == conv_id).first()
                if s_rec:
                    s_rec.updated_at = datetime.now(timezone.utc)
                db.commit()
        except Exception as db_err:
            logger.error("Failed to persist assistant message to DB: %s", db_err)

    done_payload = {
        "type": "done",
        "conversation_id": conv_id,
        "full_text": accumulated_text,
        "aborted": aborted_by_client,
    }
    yield f"data: {json.dumps(done_payload)}\n\n"
