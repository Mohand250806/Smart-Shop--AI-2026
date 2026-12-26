"""Pydantic schemas for the SMARTSHOP AI Shopping Copilot (/api/chat)."""

from typing import Any, Dict, List, Optional
from pydantic import AliasChoices, BaseModel, Field


class ChatHistoryItem(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = ""
    product_ids: List[int] = Field(default_factory=list)
    products: List[Dict[str, Any]] = Field(default_factory=list)


class ChatBotRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_history: List[ChatHistoryItem] = Field(
        default_factory=list,
        validation_alias=AliasChoices("conversation_history", "history"),
    )
    conversation_id: Optional[int] = Field(default=None, ge=1)


class StoreOfferItem(BaseModel):
    store: str
    price: float
    availability: str = "Available"
    url: Optional[str] = None
    is_best: bool = False
    original_price: Optional[float] = None
    discount_percent: Optional[float] = None


class CopilotProductCard(BaseModel):
    id: int
    title: str
    brand: str
    category: str
    image_url: Optional[str] = None
    smart_score: Optional[float] = None
    smart_score_label: str = "Score unavailable"
    lowest_price: Optional[float] = None
    original_price: Optional[float] = None
    discount_percent: Optional[float] = None
    currency: str = "INR"
    best_store: Optional[str] = None
    availability: str = "Available"
    status_label: Optional[str] = None  # "Best Deal" | "30-Day Low" | "Fair Price" | None
    product_url: Optional[str] = None
    stores: List[StoreOfferItem] = Field(default_factory=list)
    specs: Dict[str, Any] = Field(default_factory=dict)
    price_insight: Optional[str] = None
    is_refurbished: bool = False
    condition: Optional[str] = None
    warranty_info: Optional[str] = None
    is_mock: bool = False


class ComparisonCell(BaseModel):
    text: str
    is_mono: bool = False
    highlight: bool = False


class ComparisonRow(BaseModel):
    label: str
    values: List[ComparisonCell]
    product_id: Optional[int] = None
    image_url: Optional[str] = None
    product_url: Optional[str] = None


class ComparisonTablePayload(BaseModel):
    title: str = "Product Comparison"
    columns: List[str] = Field(default_factory=list)
    rows: List[ComparisonRow] = Field(default_factory=list)


class ChatBotResponse(BaseModel):
    reply: str
    products: List[CopilotProductCard] = Field(default_factory=list)
    comparison: Optional[ComparisonTablePayload] = None
    provider_used: str = "gemini"
    model_used: Optional[str] = None
    data_source: str = "PostgreSQL & Live Store Providers"
    is_mock: bool = False
