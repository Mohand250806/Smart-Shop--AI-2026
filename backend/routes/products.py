"""Universal product search, multi-store comparison, store, and offer routes."""

from typing import List, Optional
from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from database.session import get_db
from schemas.product import (
    CompleteSpecsRequest,
    MultiProductCompareResponse,
    OfferCategorySummary,
    OfferRefreshResponse,
    OfferResponse,
    ProductDetailResponse,
    ProductSearchResponse,
    ProviderInfoResponse,
    StoreComparisonResponse,
    StoreResponse,
    StructuredSpecificationsResponse,
)
from services.ai.ai_manager import AIManager, get_ai_manager
from services.spec_service import (
    complete_missing_specifications,
    get_structured_specifications,
)
from services.catalog_service import (
    compare_products_by_ids,
    get_offer_categories,
    get_offer_detail,
    get_product_detail,
    list_brands,
    list_categories,
    list_offers,
    list_stores,
    refresh_offers,
)
from services.product_service import (
    get_provider_status_info,
    refresh_and_compare_stores,
    universal_search,
)
from utils.rate_limit import enforce_rate_limit

router = APIRouter(tags=["Catalog & Search"])


@router.get("/products", response_model=ProductSearchResponse)
def list_or_search_products(
    q: Optional[str] = Query(default=None, max_length=200),
    category: Optional[str] = Query(default=None, max_length=80),
    brand: Optional[str] = Query(default=None, max_length=80),
    store: Optional[str] = Query(default=None, max_length=80),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    sort_by: str = Query(default="relevance", pattern="^(relevance|price_asc|price_desc|rating_desc|discount_desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Universal product search supporting natural language, category/brand/store/price/rating filters, and sorting."""
    return universal_search(
        db=db,
        q=q,
        category=category,
        brand=brand,
        store=store,
        min_price=min_price,
        max_price=max_price,
        min_rating=min_rating,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@router.get("/products/providers", response_model=ProviderInfoResponse)
def get_product_providers():
    """Return active product data provider configuration and availability (no secrets)."""
    return get_provider_status_info()


@router.get("/products/categories", response_model=List[str])
def get_categories(db: Session = Depends(get_db)):
    """List distinct product categories stored in the database."""
    return list_categories(db)


@router.get("/products/brands", response_model=List[str])
def get_brands(
    category: Optional[str] = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
):
    """List distinct product brands stored in the database."""
    return list_brands(db, category=category)


@router.get("/products/compare", response_model=MultiProductCompareResponse)
def compare_multiple_products(
    ids: str = Query(..., description="Comma-separated product IDs (max 4), e.g. 1,2,3"),
    db: Session = Depends(get_db),
):
    """Side-by-side comparison payload for up to 4 products."""
    try:
        parsed_ids = [int(part.strip()) for part in ids.split(",") if part.strip()]
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Query parameter 'ids' must be comma-separated integers.",
        ) from exc

    if not parsed_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide at least one product ID to compare.",
        )
    return compare_products_by_ids(db, parsed_ids)


@router.get("/products/{product_id}", response_model=ProductDetailResponse)
def get_product_by_id(product_id: int, db: Session = Depends(get_db)):
    """Get a single product with multi-store price comparison and historical price points."""
    product = get_product_detail(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return product


@router.get("/products/{product_id}/prices", response_model=StoreComparisonResponse)
def compare_product_store_prices(
    product_id: int,
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Compare available store offers for a product sorted lowest-to-highest."""
    comparison = refresh_and_compare_stores(db, product_id, refresh=refresh)
    if not comparison:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return comparison


@router.get("/products/{product_id}/specifications", response_model=StructuredSpecificationsResponse)
def get_product_specifications(
    product_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Return organized category-specific specifications marking verified vs AI-assisted vs unavailable."""
    specs = get_structured_specifications(db, product_id)
    if not specs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return specs


@router.post(
    "/products/{product_id}/specifications/complete",
    response_model=StructuredSpecificationsResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def complete_product_specifications_ai(
    product_id: int = Path(..., ge=1),
    payload: Optional[CompleteSpecsRequest] = Body(default=None),
    db: Session = Depends(get_db),
    ai_manager: AIManager = Depends(get_ai_manager),
):
    """Use Gemini AI to complete strictly missing specifications without overwriting verified data."""
    req = payload or CompleteSpecsRequest()
    specs = complete_missing_specifications(
        db=db,
        product_id=product_id,
        force=req.force,
        auto_triggered=req.auto_triggered,
        preferred_provider=req.preferred_provider or "gemini",
        ai_manager=ai_manager,
    )
    if not specs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return specs


@router.get("/stores", response_model=List[StoreResponse])
def get_stores(db: Session = Depends(get_db)):
    """List verified stores registered in the platform."""
    return [StoreResponse.model_validate(s) for s in list_stores(db)]


@router.get("/offers", response_model=List[OfferResponse])
def get_offers(
    event_name: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=80),
    retailer: Optional[str] = Query(default=None, max_length=120),
    sort_by: str = Query(default="discount_desc", pattern="^(discount_desc|expiring_soon|newest)$"),
    include_expired: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """List verified seasonal/festival/retailer offers with expiry metadata and sorting."""
    return list_offers(
        db,
        event_name=event_name,
        category=category,
        retailer=retailer,
        sort_by=sort_by,
        include_expired=include_expired,
    )


@router.get("/offers/categories", response_model=List[OfferCategorySummary])
def list_offer_categories(db: Session = Depends(get_db)):
    """List standard Smart Offers Hub categories with active unexpired offer counts."""
    return get_offer_categories(db)


@router.post(
    "/offers/refresh",
    response_model=OfferRefreshResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def refresh_offers_from_provider(
    query: Optional[str] = Query(default=None, max_length=160),
    db: Session = Depends(get_db),
):
    """Refresh offers safely from configured product provider without overwriting on failures."""
    return refresh_offers(db, query=query)


@router.get("/offers/{offer_id}", response_model=OfferResponse)
def get_single_offer(
    offer_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Get detail of a single offer including expiry and coupon verification status."""
    offer = get_offer_detail(db, offer_id)
    if not offer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found.")
    return offer
