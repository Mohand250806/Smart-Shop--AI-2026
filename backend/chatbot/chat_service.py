"""Orchestration service for the SMARTSHOP AI Shopping Copilot (/api/chat)."""

from typing import Optional
from sqlalchemy.orm import Session

from chatbot.gemini_service import generate_gemini_reply
from chatbot.product_context import gather_copilot_context
from chatbot.response_schema import ChatBotRequest, ChatBotResponse
from config.settings import Settings


def handle_copilot_chat(
    db: Session,
    payload: ChatBotRequest,
    settings: Optional[Settings] = None,
) -> ChatBotResponse:
    """Process a Shopping Copilot chat request using verified catalog context and Gemini."""
    user_text = payload.message.strip()
    bundle = gather_copilot_context(
        db=db,
        message=user_text,
        conversation_history=payload.conversation_history,
    )

    reply_text, provider_used, model_used = generate_gemini_reply(
        message=user_text,
        conversation_history=payload.conversation_history,
        bundle=bundle,
        settings=settings,
    )

    return ChatBotResponse(
        reply=reply_text,
        products=bundle.products,
        comparison=bundle.comparison,
        provider_used=provider_used,
        model_used=model_used,
        data_source=bundle.data_source,
        is_mock=False,
    )
