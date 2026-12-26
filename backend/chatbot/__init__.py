"""SMARTSHOP AI Shopping Copilot backend package."""

from chatbot.chat_service import handle_copilot_chat
from chatbot.response_schema import ChatBotRequest, ChatBotResponse

__all__ = ["ChatBotRequest", "ChatBotResponse", "handle_copilot_chat"]
