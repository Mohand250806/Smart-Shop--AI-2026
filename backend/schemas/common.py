"""Shared Pydantic schemas across API modules."""

from typing import Optional
from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str


class PaginationMeta(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int


class IntegrationStatus(BaseModel):
    ai_provider: str
    groq_configured: bool
    groq_model: str
    gemini_configured: bool
    gemini_model: str
    product_provider: str
    product_api_configured: bool
    youtube_configured: bool


class DatabaseStatus(BaseModel):
    connected: bool
    engine: Optional[str] = None
    error: Optional[str] = None
