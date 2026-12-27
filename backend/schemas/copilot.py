"""Pydantic schemas for Google Gemini Copilot API."""

from typing import List, Optional
from pydantic import BaseModel, Field


class CopilotChatRequest(BaseModel):
    """Payload for initiating a streaming Copilot chat turn."""

    message: str = Field(..., min_length=1, max_length=6000, description="The user prompt text.")
    conversation_id: Optional[int] = Field(default=None, description="Existing conversation ID to continue.")
    context: Optional[List[dict]] = Field(default=None, description="Optional extra client context.")


class CopilotCreateConversationRequest(BaseModel):
    """Payload for creating a new conversation."""

    title: Optional[str] = Field(default="New Chat", max_length=200)


class CopilotRenameConversationRequest(BaseModel):
    """Payload for renaming an existing conversation."""

    title: str = Field(..., min_length=1, max_length=200, description="New title for the conversation.")


class CopilotConversationSummary(BaseModel):
    """Summary item for conversation sidebar."""

    id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int
    last_message: str


class CopilotMessageItem(BaseModel):
    """Individual message in conversation detail."""

    id: int
    role: str
    content: str
    provider_used: str
    model_used: str
    created_at: str


class CopilotConversationDetail(BaseModel):
    """Full detail of a conversation with all messages."""

    id: int
    title: str
    created_at: str
    updated_at: str
    messages: List[CopilotMessageItem]
