"""Price Intelligence, Price History, Smart Shopping Score, Buy Advice, and Snapshot API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database.session import get_db
from schemas.intelligence import (
    BuyAdviceResponse,
    PriceHistoryDetailResponse,
    PriceIntelligenceResponse,
    PriceSnapshotRequest,
    PriceSnapshotResponse,
    SmartScoreResponse,
)
from services.price_intelligence_service import (
    analyze_price_intelligence,
    generate_buy_advice,
    get_product_price_history_detail,
)
from services.price_snapshot_service import capture_price_snapshots
from services.scoring_service import calculate_smart_shopping_score
from services.workspace_service import evaluate_price_alerts
from utils.rate_limit import enforce_rate_limit

router = APIRouter(tags=["Price Intelligence & Scoring"])


@router.get("/products/{product_id}/price-intelligence", response_model=PriceIntelligenceResponse)
def get_price_intelligence(
    product_id: int,
    include_ai: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Return historical price analysis, store spread, trend label, and 7/30/90/180d deltas."""
    res = analyze_price_intelligence(db, product_id, include_ai=include_ai)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.get("/products/{product_id}/price-history", response_model=PriceHistoryDetailResponse)
def get_price_history(product_id: int, db: Session = Depends(get_db)):
    """Return chronological price history with seed vs verified live snapshot counts."""
    res = get_product_price_history_detail(db, product_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.get("/products/{product_id}/smart-score", response_model=SmartScoreResponse)
def get_smart_shopping_score(product_id: int, db: Session = Depends(get_db)):
    """Calculate transparent, deterministic 0-100 Smart Shopping Score with breakdown."""
    res = calculate_smart_shopping_score(db, product_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.get("/products/{product_id}/buy-advice", response_model=BuyAdviceResponse)
def get_buy_now_or_wait_advice(
    product_id: int,
    include_ai: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Return deterministic BUY NOW / GOOD DEAL / WAIT / INSUFFICIENT DATA recommendation."""
    res = generate_buy_advice(db, product_id, include_ai=include_ai)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return res


@router.post(
    "/prices/snapshot",
    response_model=PriceSnapshotResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def trigger_price_snapshot(
    payload: PriceSnapshotRequest,
    db: Session = Depends(get_db),
):
    """Capture deduplicated price snapshots and evaluate active price alerts against latest prices."""
    res = capture_price_snapshots(
        db=db,
        product_id=payload.product_id,
        query=payload.query,
        force=payload.force,
    )
    if res.products_checked > 0:
        evaluate_price_alerts(db=db, product_id=payload.product_id, evaluate_all=True)
    return res
