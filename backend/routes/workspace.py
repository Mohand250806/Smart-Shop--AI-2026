"""Persistent Wishlist, Price Alerts, Notifications, and Scheduler Status API routes."""

from typing import List, Optional
from fastapi import APIRouter, Body, Depends, Path, Query, Request, Response, status
from sqlalchemy.orm import Session

from database.session import get_db
from models.user import User
from schemas.common import MessageResponse
from schemas.workspace import (
    NotificationListResponse,
    NotificationResponse,
    PriceAlertCreateRequest,
    PriceAlertEvaluateResponse,
    PriceAlertResponse,
    PriceAlertUpdateRequest,
    SchedulerStatusResponse,
    UnreadCountResponse,
    WishlistCreateRequest,
    WishlistItemResponse,
    WishlistListResponse,
)
from services.scheduler_service import scheduler_manager
from services.workspace_service import (
    add_to_wishlist,
    create_price_alert,
    delete_notification,
    delete_price_alert,
    evaluate_price_alerts,
    get_unread_notification_count,
    list_notifications,
    list_price_alerts,
    list_wishlist,
    mark_all_notifications_read,
    mark_notification_read,
    remove_from_wishlist,
    update_price_alert,
)
from utils.rate_limit import enforce_rate_limit
from utils.security import (
    ensure_guest_session_cookie,
    extract_guest_session_id,
    get_optional_user,
)

router = APIRouter(tags=["Wishlist, Price Alerts & Notifications"])


# ---------------------------------------------------------------------------
# Wishlist Routes (Part B)
# ---------------------------------------------------------------------------


@router.get("/wishlist", response_model=WishlistListResponse)
def get_my_wishlist(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Fetch persistent wishlist items enriched with live lowest prices, trends, and Smart Score."""
    guest_id = ensure_guest_session_cookie(request, response) if current_user is None else None
    return list_wishlist(db=db, current_user=current_user, guest_session_id=guest_id)


@router.post("/wishlist", response_model=WishlistItemResponse, status_code=status.HTTP_201_CREATED)
def add_wishlist_item(
    payload: WishlistCreateRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Save a product to the authenticated user or signed guest session wishlist."""
    guest_id = ensure_guest_session_cookie(request, response) if current_user is None else None
    return add_to_wishlist(
        db=db,
        payload=payload,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.delete("/wishlist/{wishlist_id}", response_model=MessageResponse)
def delete_wishlist_item(
    wishlist_id: int = Path(..., ge=1),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Remove a saved wishlist item after verifying user or guest-cookie ownership."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    remove_from_wishlist(
        db=db,
        wishlist_id=wishlist_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message="Removed from wishlist.")


# ---------------------------------------------------------------------------
# Price Alert Routes (Part C)
# ---------------------------------------------------------------------------


@router.get("/price-alerts", response_model=List[PriceAlertResponse])
def get_my_price_alerts(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """List price alerts owned by the authenticated user or signed guest session."""
    guest_id = ensure_guest_session_cookie(request, response) if current_user is None else None
    return list_price_alerts(db=db, current_user=current_user, guest_session_id=guest_id)


@router.post(
    "/price-alerts",
    response_model=PriceAlertResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
def create_my_price_alert(
    payload: PriceAlertCreateRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Create and immediately evaluate a persistent price drop / target alert."""
    guest_id = ensure_guest_session_cookie(request, response) if current_user is None else None
    return create_price_alert(
        db=db,
        payload=payload,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.post(
    "/price-alerts/evaluate",
    response_model=PriceAlertEvaluateResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def evaluate_my_price_alerts(
    request: Request,
    product_id: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Evaluate active price alerts for the current user or guest against latest stored prices."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return evaluate_price_alerts(
        db=db,
        product_id=product_id,
        current_user=current_user,
        guest_session_id=guest_id,
        evaluate_all=False,
    )


@router.patch("/price-alerts/{alert_id}", response_model=PriceAlertResponse)
def update_my_price_alert(
    payload: PriceAlertUpdateRequest,
    alert_id: int = Path(..., ge=1),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Edit target price, store selection, or pause/resume an existing alert."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return update_price_alert(
        db=db,
        alert_id=alert_id,
        payload=payload,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.delete("/price-alerts/{alert_id}", response_model=MessageResponse)
def delete_my_price_alert(
    alert_id: int = Path(..., ge=1),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Delete a price alert after verifying ownership."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    delete_price_alert(
        db=db,
        alert_id=alert_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message="Price alert deleted.")


# ---------------------------------------------------------------------------
# Notification Routes (Part D)
# ---------------------------------------------------------------------------


@router.get("/notifications", response_model=NotificationListResponse)
def get_my_notifications(
    request: Request,
    response: Response,
    notification_type: Optional[str] = Query(default=None, max_length=60),
    unread_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Fetch paginated persistent notifications belonging to the authenticated user or guest."""
    guest_id = ensure_guest_session_cookie(request, response) if current_user is None else None
    return list_notifications(
        db=db,
        current_user=current_user,
        guest_session_id=guest_id,
        notification_type=notification_type,
        unread_only=unread_only,
        page=page,
        page_size=page_size,
    )


@router.get("/notifications/unread-count", response_model=UnreadCountResponse)
def get_my_unread_count(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Return unread notification count strictly scoped to owner."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    count = get_unread_notification_count(
        db=db,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return UnreadCountResponse(unread_count=count)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
def read_single_notification(
    notification_id: int = Path(..., ge=1),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Mark one notification as read after validating owner permissions."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    return mark_notification_read(
        db=db,
        notification_id=notification_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )


@router.post("/notifications/mark-all-read", response_model=MessageResponse)
def read_all_notifications(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Mark all unread notifications owned by the user or guest session as read."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    updated = mark_all_notifications_read(
        db=db,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message=f"Marked {updated} notification(s) as read.")


@router.delete("/notifications/{notification_id}", response_model=MessageResponse)
def remove_single_notification(
    notification_id: int = Path(..., ge=1),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Delete one notification after validating owner permissions."""
    guest_id = extract_guest_session_id(request) if current_user is None else None
    delete_notification(
        db=db,
        notification_id=notification_id,
        current_user=current_user,
        guest_session_id=guest_id,
    )
    return MessageResponse(message="Notification deleted.")


# ---------------------------------------------------------------------------
# Background Scheduler Inspection Route (Part H)
# ---------------------------------------------------------------------------


@router.get("/scheduler/status", response_model=SchedulerStatusResponse)
def get_scheduler_status():
    """Return honest live status of opt-in background price monitoring & offer refresh jobs."""
    return scheduler_manager.status()
