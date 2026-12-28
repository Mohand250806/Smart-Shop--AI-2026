"""Product, Store, Price Comparison, Price History, and Offer Pydantic schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict


class StoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    domain: Optional[str] = None
    logo_url: Optional[str] = None
    trust_score: float
    is_verified: bool


class ProductVariantResponse(BaseModel):
    id: str
    sku: Optional[str] = None
    title: str
    price_delta: float = 0.0
    price: Optional[float] = None
    currency: str = "INR"
    attributes: Dict[str, Any] = {}
    is_default: bool = False
    in_stock: bool = True
    images: List[str] = []
    specs_diff: Dict[str, Any] = {}


class ProductPriceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    store_name: str
    store_slug: str
    store_domain: Optional[str] = None
    current_price: float
    original_price: Optional[float] = None
    discount_percent: Optional[float] = None
    currency: str
    delivery_info: Optional[str] = None
    shipping_info: Optional[str] = None
    availability: str
    condition: Optional[str] = "New"
    product_url: str
    rating: Optional[float] = None
    is_lowest: bool = False
    last_checked_at: datetime
    variant_sku: Optional[str] = None
    variant_id: Optional[str] = None
    match_type: str = "exact"  # "exact" or "near"
    match_difference: Optional[str] = None


class PriceHistoryPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    store_name: str
    price: float
    original_price: Optional[float] = None
    currency: str
    recorded_at: datetime
    variant_id: Optional[str] = None


class ProductSummaryResponse(BaseModel):
    id: int
    external_id: Optional[str] = None
    source_provider: str
    title: str
    slug: str
    brand: str
    category: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    specs_json: Dict[str, Any]
    rating: Optional[float] = None
    review_count: int
    is_reference_seed: bool
    lowest_price: Optional[float] = None
    highest_price: Optional[float] = None
    currency: str = "INR"
    store_count: int = 0
    lowest_store_name: Optional[str] = None
    lowest_product_url: Optional[str] = None
    discount_percent: Optional[float] = None
    variants: List[ProductVariantResponse] = []


class ProductDetailResponse(ProductSummaryResponse):
    prices: List[ProductPriceResponse]
    price_history: List[PriceHistoryPoint]
    variants: List[ProductVariantResponse] = []
    active_variant_id: Optional[str] = None
    category_attributes: List[str] = []


class ParsedQueryInfo(BaseModel):
    raw_query: Optional[str] = None
    keywords: List[str] = []
    inferred_category: Optional[str] = None
    inferred_brand: Optional[str] = None
    inferred_min_price: Optional[float] = None
    inferred_max_price: Optional[float] = None
    inferred_min_rating: Optional[float] = None


class ProductSearchResponse(BaseModel):
    items: List[ProductSummaryResponse]
    total: int
    page: int
    page_size: int
    provider_used: str
    provider_status: str
    notice: Optional[str] = None
    parsed_query: Optional[ParsedQueryInfo] = None


class StoreComparisonResponse(BaseModel):
    product_id: int
    product_title: str
    currency: str
    lowest_price: Optional[float] = None
    highest_price: Optional[float] = None
    savings_vs_highest: float = 0.0
    lowest_store_name: Optional[str] = None
    store_count: int
    prices: List[ProductPriceResponse]


class MultiProductCompareResponse(BaseModel):
    products: List[ProductDetailResponse]
    spec_keys: List[str]
    best_price_product_id: Optional[int] = None
    best_rating_product_id: Optional[int] = None


class ProviderInfoResponse(BaseModel):
    active_provider: str
    external_api_configured: bool
    available_providers: List[Dict[str, Any]]


class OfferResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: Optional[int] = None
    store_name: Optional[str] = None
    retailer_name: Optional[str] = None
    product_id: Optional[int] = None
    product_name: Optional[str] = None
    title: str
    description: str
    event_name: str
    category: Optional[str] = None
    coupon_code: Optional[str] = None
    coupon_verified: bool = False
    discount_text: str
    original_price: Optional[float] = None
    offer_price: Optional[float] = None
    discount_percent: Optional[float] = None
    min_spend: Optional[float] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_expired: bool = False
    is_expiring_soon: bool = False
    offer_url: str
    source_provider: str
    is_reference_seed: bool = False
    is_verified: bool
    last_verified_at: Optional[datetime] = None


class OfferCategorySummary(BaseModel):
    category: str
    active_count: int = 0


class OfferRefreshResponse(BaseModel):
    status: str  # ok | awaiting_api_configuration | provider_error_preserved
    provider_used: str
    offers_created: int = 0
    skipped_duplicates: int = 0
    notice: Optional[str] = None


class SpecSourceRef(BaseModel):
    title: str
    url: Optional[str] = None
    source_type: str = "web_grounded"  # database | retailer_feed | web_grounded | ai_model


class SpecAttributeItem(BaseModel):
    key: str
    label: str
    value: str
    source: str  # verified | ai_assisted | unavailable
    source_label: Optional[str] = None
    source_url: Optional[str] = None


class SpecSectionResponse(BaseModel):
    section: str
    attributes: List[SpecAttributeItem] = []


class StructuredSpecificationsResponse(BaseModel):
    product_id: int
    product_title: str
    category: str
    model_variant_matched: Optional[str] = None
    sections: List[SpecSectionResponse] = []
    verified_count: int = 0
    ai_assisted_count: int = 0
    unavailable_count: int = 0
    missing_field_keys: List[str] = []
    needs_ai_completion: bool = False
    ai_status: str = "not_requested"
    provider_used: str = "none"
    model_used: str = "none"
    web_grounded: bool = False
    sources: List[SpecSourceRef] = []
    cached: bool = False
    completed_at: Optional[datetime] = None
    disclaimer: str = (
        "Verified values come directly from PostgreSQL/retailer feeds. "
        "AI-Assisted values were retrieved by Gemini for this exact model and variant and never overwrite verified specs."
    )
    notice: Optional[str] = None


class CompleteSpecsRequest(BaseModel):
    force: bool = False
    auto_triggered: bool = False
    preferred_provider: Optional[str] = "gemini"
