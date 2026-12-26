"""Pydantic schemas for Persistent Wishlist, Price Alerts, Notifications, and Scheduler Status."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from schemas.product import ProductSummaryResponse


class WishlistCreateRequest(BaseModel):
    product_id: int = Field(..., ge=1)
    notes: Optional[str] = Field(default=None, max_length=500)


class WishlistItemResponse(BaseModel):
    id: int
    product_id: int
    product: ProductSummaryResponse
    current_lowest_price: Optional[float] = None
    lowest_store_name: Optional[str] = None
    lowest_product_url: Optional[str] = None
    currency: str = "INR"
    historical_min_price: Optional[float] = None
    historical_avg_price: Optional[float] = None
    historical_max_price: Optional[float] = None
    price_trend: str = "Insufficient Data"
    smart_score: Optional[float] = None
    smart_grade: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class WishlistListResponse(BaseModel):
    items: List[WishlistItemResponse] = []
    total: int = 0


class PriceAlertCreateRequest(BaseModel):
    product_id: int = Field(..., ge=1)
    target_price: float = Field(..., gt=0)
    store_id: Optional[int] = Field(default=None, ge=1)
    target_drop_percent: Optional[float] = Field(default=None, gt=0, lt=100)
    currency: str = Field(default="INR", min_length=3, max_length=10)


class PriceAlertUpdateRequest(BaseModel):
    target_price: Optional[float] = Field(default=None, gt=0)
    store_id: Optional[int] = Field(default=None, ge=1)
    clear_store: bool = False
    target_drop_percent: Optional[float] = Field(default=None, gt=0, lt=100)
    is_active: Optional[bool] = None


class PriceAlertResponse(BaseModel):
    id: int
    product_id: int
    product_title: str
    product_brand: str
    product_category: str
    product_image_url: Optional[str] = None
    store_id: Optional[int] = None
    store_name: Optional[str] = None
    target_price: float
    target_drop_percent: Optional[float] = None
    baseline_price: Optional[float] = None
    current_price: Optional[float] = None
    current_store_name: Optional[str] = None
    last_evaluated_price: Optional[float] = None
    last_evaluated_at: Optional[datetime] = None
    last_triggered_price: Optional[float] = None
    currency: str = "INR"
    is_active: bool
    alert_status: str
    triggered: bool
    trigger_count: int
    triggered_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    evaluation_note: Optional[str] = None


class PriceAlertEvaluateResponse(BaseModel):
    evaluated_count: int
    triggered_count: int
    notifications_created: int
    skipped_unavailable_prices: int
    alerts: List[PriceAlertResponse] = []


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: Optional[int] = None
    price_alert_id: Optional[int] = None
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: List[NotificationResponse] = []
    total: int
    unread_count: int
    page: int
    page_size: int
    total_pages: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class SchedulerStatusResponse(BaseModel):
    enabled: bool
    running: bool
    interval_minutes: int
    offer_refresh_interval_minutes: int
    last_run_at: Optional[datetime] = None
    last_run_status: str
    last_error: Optional[str] = None
    notice: str
