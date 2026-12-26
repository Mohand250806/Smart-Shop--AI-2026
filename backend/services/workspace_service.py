"""PostgreSQL-persistent Wishlist, Price Alert Evaluation Engine, and Notification service."""

from datetime import datetime, timezone
import math
from typing import Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from models.product import PriceHistory, Product, ProductPrice
from models.store import Store
from models.user import Notification, PriceAlert, User, Wishlist
from schemas.workspace import (
    NotificationListResponse,
    NotificationResponse,
    PriceAlertCreateRequest,
    PriceAlertEvaluateResponse,
    PriceAlertResponse,
    PriceAlertUpdateRequest,
    WishlistCreateRequest,
    WishlistItemResponse,
    WishlistListResponse,
)
from services.catalog_service import _summarize_product
from services.price_intelligence_service import _classify_trend, _ensure_utc
from services.scoring_service import calculate_smart_shopping_score

CANONICAL_NOTIFICATION_TYPES: Dict[str, str] = {
    "price drop": "Price Drop",
    "price_drop": "Price Drop",
    "price target reached": "Price Target Reached",
    "price_target_reached": "Price Target Reached",
    "target_met": "Price Target Reached",
    "wishlist update": "Wishlist Update",
    "wishlist_update": "Wishlist Update",
    "offer available": "Offer Available",
    "offer_available": "Offer Available",
    "product availability update": "Product Availability Update",
    "product_availability_update": "Product Availability Update",
    "system notification": "System Notification",
    "system_notification": "System Notification",
    "alert_created": "System Notification",
}


def normalize_notification_type(raw: Optional[str]) -> str:
    if not raw:
        return "System Notification"
    return CANONICAL_NOTIFICATION_TYPES.get(raw.strip().lower(), "System Notification")


def _owner_filter_clauses(model_cls, current_user: Optional[User], guest_session_id: Optional[str]):
    if current_user is not None:
        return [model_cls.user_id == current_user.id]
    if guest_session_id:
        return [model_cls.user_id.is_(None), model_cls.guest_session_id == guest_session_id]
    return None


def _assert_resource_owner(
    row,
    current_user: Optional[User],
    guest_session_id: Optional[str],
    entity_name: str,
):
    """Enforce strict user_id or signed guest-cookie ownership on private workspace records."""
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{entity_name} not found.")
    if row.user_id is not None:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Authentication required to access this {entity_name.lower()}.",
            )
        if row.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You do not have permission to access this {entity_name.lower()}.",
            )
    else:
        if not guest_session_id or not row.guest_session_id or row.guest_session_id != guest_session_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You do not have permission to access this {entity_name.lower()}.",
            )
    return row


# ---------------------------------------------------------------------------
# Notifications Service (Part D)
# ---------------------------------------------------------------------------


def create_notification_safe(
    db: Session,
    user_id: Optional[int],
    guest_session_id: Optional[str],
    title: str,
    message: str,
    notification_type: str,
    product_id: Optional[int] = None,
    price_alert_id: Optional[int] = None,
    dedup_key: Optional[str] = None,
    metadata_json: Optional[dict] = None,
) -> Optional[Notification]:
    """Insert a persistent notification unless an identical dedup_key already exists for this owner."""
    if user_id is None and not guest_session_id:
        return None

    canonical_type = normalize_notification_type(notification_type)
    if dedup_key:
        stmt = select(Notification).where(Notification.dedup_key == dedup_key[:128])
        if user_id is not None:
            stmt = stmt.where(Notification.user_id == user_id)
        else:
            stmt = stmt.where(Notification.user_id.is_(None), Notification.guest_session_id == guest_session_id)
        if db.scalar(stmt.limit(1)):
            return None

    notif = Notification(
        user_id=user_id,
        guest_session_id=None if user_id is not None else guest_session_id,
        product_id=product_id,
        price_alert_id=price_alert_id,
        title=title[:200],
        message=message,
        notification_type=canonical_type,
        dedup_key=dedup_key[:128] if dedup_key else None,
        metadata_json=metadata_json,
        is_read=False,
    )
    db.add(notif)
    db.flush()
    return notif


def get_unread_notification_count(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> int:
    clauses = _owner_filter_clauses(Notification, current_user, guest_session_id)
    if not clauses:
        return 0
    return int(
        db.scalar(
            select(func.count(Notification.id)).where(*clauses, Notification.is_read.is_(False))
        )
        or 0
    )


def list_notifications(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str],
    notification_type: Optional[str] = None,
    unread_only: bool = False,
    page: int = 1,
    page_size: int = 15,
) -> NotificationListResponse:
    clauses = _owner_filter_clauses(Notification, current_user, guest_session_id)
    if not clauses:
        return NotificationListResponse(
            items=[], total=0, unread_count=0, page=page, page_size=page_size, total_pages=1
        )

    unread = get_unread_notification_count(db, current_user, guest_session_id)
    where_clauses = list(clauses)
    if unread_only:
        where_clauses.append(Notification.is_read.is_(False))
    if notification_type and notification_type.strip().lower() != "all":
        canon = normalize_notification_type(notification_type)
        where_clauses.append(func.lower(Notification.notification_type) == canon.lower())

    total = int(db.scalar(select(func.count(Notification.id)).where(*where_clauses)) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    rows = list(
        db.scalars(
            select(Notification)
            .where(*where_clauses)
            .order_by(desc(Notification.created_at), desc(Notification.id))
            .offset(offset)
            .limit(page_size)
        ).all()
    )
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(r) for r in rows],
        total=total,
        unread_count=unread,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def mark_notification_read(
    db: Session,
    notification_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> NotificationResponse:
    row = _assert_resource_owner(
        db.get(Notification, notification_id),
        current_user,
        guest_session_id,
        "Notification",
    )
    row.is_read = True
    db.flush()
    return NotificationResponse.model_validate(row)


def mark_all_notifications_read(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> int:
    clauses = _owner_filter_clauses(Notification, current_user, guest_session_id)
    if not clauses:
        return 0
    rows = list(
        db.scalars(select(Notification).where(*clauses, Notification.is_read.is_(False))).all()
    )
    for row in rows:
        row.is_read = True
    db.flush()
    return len(rows)


def delete_notification(
    db: Session,
    notification_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> None:
    row = _assert_resource_owner(
        db.get(Notification, notification_id),
        current_user,
        guest_session_id,
        "Notification",
    )
    db.delete(row)
    db.flush()


# ---------------------------------------------------------------------------
# Wishlist Service (Part B)
# ---------------------------------------------------------------------------


def _enrich_wishlist_item(db: Session, row: Wishlist) -> WishlistItemResponse:
    prod = row.product
    summary = _summarize_product(prod)

    history_sorted = sorted(
        prod.price_history or [],
        key=lambda h: (_ensure_utc(h.recorded_at) or datetime.min.replace(tzinfo=timezone.utc), h.id),
    )
    h_min = min((h.price for h in history_sorted), default=None)
    h_max = max((h.price for h in history_sorted), default=None)
    h_avg = round(sum(h.price for h in history_sorted) / len(history_sorted), 2) if history_sorted else None
    trend = _classify_trend(history_sorted, summary.lowest_price)

    score_res = calculate_smart_shopping_score(db, prod.id)
    return WishlistItemResponse(
        id=row.id,
        product_id=prod.id,
        product=summary,
        current_lowest_price=summary.lowest_price,
        lowest_store_name=summary.lowest_store_name,
        lowest_product_url=summary.lowest_product_url,
        currency=summary.currency,
        historical_min_price=h_min,
        historical_avg_price=h_avg,
        historical_max_price=h_max,
        price_trend=trend,
        smart_score=score_res.total_score if score_res else None,
        smart_grade=score_res.grade if score_res else None,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_wishlist(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> WishlistListResponse:
    clauses = _owner_filter_clauses(Wishlist, current_user, guest_session_id)
    if not clauses:
        return WishlistListResponse(items=[], total=0)

    stmt = (
        select(Wishlist)
        .options(
            joinedload(Wishlist.product).joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(Wishlist.product).joinedload(Product.price_history),
        )
        .where(*clauses)
        .order_by(desc(Wishlist.created_at), desc(Wishlist.id))
    )
    rows = list(db.scalars(stmt).unique().all())
    items = [_enrich_wishlist_item(db, r) for r in rows if r.product is not None]
    return WishlistListResponse(items=items, total=len(items))


def add_to_wishlist(
    db: Session,
    payload: WishlistCreateRequest,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> WishlistItemResponse:
    product = db.scalars(
        select(Product)
        .options(joinedload(Product.prices).joinedload(ProductPrice.store), joinedload(Product.price_history))
        .where(Product.id == payload.product_id)
    ).unique().first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    clauses = _owner_filter_clauses(Wishlist, current_user, guest_session_id)
    existing = db.scalar(
        select(Wishlist).where(*clauses, Wishlist.product_id == payload.product_id).limit(1)
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product is already saved in your wishlist.",
        )

    entry = Wishlist(
        user_id=current_user.id if current_user else None,
        guest_session_id=None if current_user else guest_session_id,
        product_id=product.id,
        notes=payload.notes.strip() if payload.notes and payload.notes.strip() else None,
    )
    db.add(entry)
    db.flush()
    db.refresh(entry)
    entry.product = product
    return _enrich_wishlist_item(db, entry)


def remove_from_wishlist(
    db: Session,
    wishlist_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> None:
    row = _assert_resource_owner(
        db.get(Wishlist, wishlist_id),
        current_user,
        guest_session_id,
        "Wishlist item",
    )
    db.delete(row)
    db.flush()


# ---------------------------------------------------------------------------
# Price Alert Engine (Part C)
# ---------------------------------------------------------------------------


def _resolve_monitored_price(
    product: Product,
    store_id: Optional[int],
) -> Tuple[Optional[float], Optional[str], Optional[str]]:
    """Return (price, store_name, availability_note) using genuine in-stock stored offers."""
    offers = list(product.prices or [])
    if store_id is not None:
        offers = [o for o in offers if o.store_id == store_id]
        if not offers:
            return None, None, "Selected retailer does not currently list a price for this product."

    valid = [
        o
        for o in offers
        if o.current_price is not None
        and o.current_price >= 0
        and "out of stock" not in (o.availability or "").lower()
    ]
    if not valid:
        if offers:
            return None, None, "Listing is currently out of stock or unavailable."
        return None, None, "No current price recorded yet for this product."

    lowest = min(valid, key=lambda o: o.current_price)
    s_name = lowest.store.name if lowest.store else None
    return float(lowest.current_price), s_name, None


def _alert_to_response(alert: PriceAlert) -> PriceAlertResponse:
    prod = alert.product
    cur_price, cur_store, eval_note = _resolve_monitored_price(prod, alert.store_id)
    if alert.alert_status == "paused" or not alert.is_active:
        eval_note = "Monitoring paused by user."

    return PriceAlertResponse(
        id=alert.id,
        product_id=alert.product_id,
        product_title=prod.title,
        product_brand=prod.brand,
        product_category=prod.category,
        product_image_url=prod.image_url,
        store_id=alert.store_id,
        store_name=alert.store.name if alert.store else None,
        target_price=alert.target_price,
        target_drop_percent=alert.target_drop_percent,
        baseline_price=alert.baseline_price,
        current_price=cur_price,
        current_store_name=cur_store,
        last_evaluated_price=alert.last_evaluated_price,
        last_evaluated_at=alert.last_evaluated_at,
        last_triggered_price=alert.last_triggered_price,
        currency=alert.currency,
        is_active=alert.is_active,
        alert_status=alert.alert_status,
        triggered=(alert.alert_status == "triggered"),
        trigger_count=alert.trigger_count,
        triggered_at=alert.triggered_at,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
        evaluation_note=eval_note,
    )


def _evaluate_single_alert(db: Session, alert: PriceAlert, now: datetime) -> Tuple[bool, bool, bool]:
    """Evaluate one active alert safely. Returns (triggered_now, notif_created, unavailable_price)."""
    if not alert.is_active or alert.alert_status == "paused":
        return False, False, False

    prod = alert.product
    cur_price, store_name, _ = _resolve_monitored_price(prod, alert.store_id)
    alert.last_evaluated_at = now
    if cur_price is None:
        return False, False, True

    prev_eval_price = alert.last_evaluated_price
    alert.last_evaluated_price = cur_price

    if alert.baseline_price is None or alert.baseline_price <= 0:
        alert.baseline_price = cur_price

    target_hit = cur_price <= alert.target_price
    pct_drop = 0.0
    if alert.baseline_price and alert.baseline_price > 0:
        pct_drop = ((alert.baseline_price - cur_price) / alert.baseline_price) * 100.0
    pct_hit = (
        alert.target_drop_percent is not None
        and pct_drop >= alert.target_drop_percent
    )

    if target_hit or pct_hit:
        # Prevent duplicate notification spam if already triggered at same or lower price
        already_notified_at_price = (
            alert.alert_status == "triggered"
            and alert.last_triggered_price is not None
            and cur_price >= alert.last_triggered_price - 0.01
        )
        if already_notified_at_price:
            return False, False, False

        alert.alert_status = "triggered"
        alert.triggered_at = now
        alert.last_triggered_price = cur_price
        alert.trigger_count += 1

        if target_hit:
            n_type = "Price Target Reached"
            n_title = f"Price Target Reached: {prod.title[:120]}"
            n_msg = (
                f"{prod.title} dropped to {alert.currency} {cur_price:,.0f} "
                f"at {store_name or 'tracked store'} (target: {alert.currency} {alert.target_price:,.0f})."
            )
            dedup_key = f"alert:{alert.id}:target:{round(cur_price, 2)}"
        else:
            n_type = "Price Drop"
            n_title = f"Price Drop ({pct_drop:.1f}% Off): {prod.title[:110]}"
            n_msg = (
                f"{prod.title} fell {pct_drop:.1f}% to {alert.currency} {cur_price:,.0f} "
                f"at {store_name or 'tracked store'}."
            )
            dedup_key = f"alert:{alert.id}:pct:{round(cur_price, 2)}"

        notif = create_notification_safe(
            db=db,
            user_id=alert.user_id,
            guest_session_id=alert.guest_session_id,
            title=n_title,
            message=n_msg,
            notification_type=n_type,
            product_id=prod.id,
            price_alert_id=alert.id,
            dedup_key=dedup_key,
            metadata_json={"evaluated_price": cur_price, "store_name": store_name},
        )
        return True, (notif is not None), False

    # If price dropped notably (>= 5% since last evaluated) even before full target, issue deduplicated Price Drop alert
    if prev_eval_price is not None and prev_eval_price > 0:
        step_drop_pct = ((prev_eval_price - cur_price) / prev_eval_price) * 100.0
        if step_drop_pct >= 5.0:
            notif = create_notification_safe(
                db=db,
                user_id=alert.user_id,
                guest_session_id=alert.guest_session_id,
                title=f"Price Drop (-{step_drop_pct:.1f}%): {prod.title[:110]}",
                message=(
                    f"{prod.title} decreased from {alert.currency} {prev_eval_price:,.0f} "
                    f"to {alert.currency} {cur_price:,.0f} at {store_name or 'tracked store'}."
                ),
                notification_type="Price Drop",
                product_id=prod.id,
                price_alert_id=alert.id,
                dedup_key=f"drop:{alert.id}:{round(cur_price, 2)}",
            )
            return False, (notif is not None), False

    return False, False, False


def list_price_alerts(
    db: Session,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> List[PriceAlertResponse]:
    clauses = _owner_filter_clauses(PriceAlert, current_user, guest_session_id)
    if not clauses:
        return []

    stmt = (
        select(PriceAlert)
        .options(
            joinedload(PriceAlert.product).joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(PriceAlert.store),
        )
        .where(*clauses)
        .order_by(desc(PriceAlert.created_at), desc(PriceAlert.id))
    )
    rows = list(db.scalars(stmt).unique().all())
    return [_alert_to_response(r) for r in rows if r.product is not None]


def create_price_alert(
    db: Session,
    payload: PriceAlertCreateRequest,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> PriceAlertResponse:
    product = db.scalars(
        select(Product)
        .options(joinedload(Product.prices).joinedload(ProductPrice.store))
        .where(Product.id == payload.product_id)
    ).unique().first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    store_obj = None
    if payload.store_id is not None:
        store_obj = db.get(Store, payload.store_id)
        if not store_obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected retailer store not found.")

    clauses = _owner_filter_clauses(PriceAlert, current_user, guest_session_id)
    dup_stmt = select(PriceAlert).where(
        *clauses,
        PriceAlert.product_id == product.id,
        PriceAlert.is_active.is_(True),
        func.abs(PriceAlert.target_price - payload.target_price) < 0.01,
    )
    if payload.store_id is None:
        dup_stmt = dup_stmt.where(PriceAlert.store_id.is_(None))
    else:
        dup_stmt = dup_stmt.where(PriceAlert.store_id == payload.store_id)

    if db.scalar(dup_stmt.limit(1)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active price alert with this target already exists for this product.",
        )

    cur_price, _, _ = _resolve_monitored_price(product, payload.store_id)
    now = datetime.now(timezone.utc)
    alert = PriceAlert(
        user_id=current_user.id if current_user else None,
        guest_session_id=None if current_user else guest_session_id,
        product_id=product.id,
        store_id=payload.store_id,
        target_price=round(float(payload.target_price), 2),
        target_drop_percent=payload.target_drop_percent,
        baseline_price=cur_price,
        last_evaluated_price=cur_price,
        last_evaluated_at=now if cur_price is not None else None,
        currency=payload.currency.upper(),
        is_active=True,
        alert_status="active",
        trigger_count=0,
    )
    alert.product = product
    alert.store = store_obj
    db.add(alert)
    db.flush()

    _evaluate_single_alert(db, alert, now)
    db.flush()
    db.refresh(alert)
    return _alert_to_response(alert)


def update_price_alert(
    db: Session,
    alert_id: int,
    payload: PriceAlertUpdateRequest,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> PriceAlertResponse:
    stmt = (
        select(PriceAlert)
        .options(
            joinedload(PriceAlert.product).joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(PriceAlert.store),
        )
        .where(PriceAlert.id == alert_id)
    )
    alert = _assert_resource_owner(
        db.scalars(stmt).unique().first(),
        current_user,
        guest_session_id,
        "Price alert",
    )

    reset_trigger = False
    if payload.target_price is not None:
        alert.target_price = round(float(payload.target_price), 2)
        alert.last_triggered_price = None
        reset_trigger = True

    if payload.clear_store:
        alert.store_id = None
        alert.store = None
        reset_trigger = True
    elif payload.store_id is not None:
        store_obj = db.get(Store, payload.store_id)
        if not store_obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected retailer store not found.")
        alert.store_id = payload.store_id
        alert.store = store_obj
        reset_trigger = True

    if payload.target_drop_percent is not None:
        alert.target_drop_percent = payload.target_drop_percent
        reset_trigger = True

    if payload.is_active is not None:
        alert.is_active = payload.is_active
        if not payload.is_active:
            alert.alert_status = "paused"
        else:
            alert.alert_status = "active"
            alert.last_triggered_price = None
            reset_trigger = True

    if reset_trigger and alert.is_active:
        alert.alert_status = "active"
        _evaluate_single_alert(db, alert, datetime.now(timezone.utc))

    db.flush()
    db.refresh(alert)
    return _alert_to_response(alert)


def delete_price_alert(
    db: Session,
    alert_id: int,
    current_user: Optional[User],
    guest_session_id: Optional[str],
) -> None:
    alert = _assert_resource_owner(
        db.get(PriceAlert, alert_id),
        current_user,
        guest_session_id,
        "Price alert",
    )
    db.delete(alert)
    db.flush()


def evaluate_price_alerts(
    db: Session,
    product_id: Optional[int] = None,
    current_user: Optional[User] = None,
    guest_session_id: Optional[str] = None,
    evaluate_all: bool = False,
) -> PriceAlertEvaluateResponse:
    """Evaluate active price alerts against recorded store prices and emit deduplicated notifications."""
    stmt = (
        select(PriceAlert)
        .options(
            joinedload(PriceAlert.product).joinedload(Product.prices).joinedload(ProductPrice.store),
            joinedload(PriceAlert.store),
        )
        .where(PriceAlert.is_active.is_(True))
    )
    if product_id is not None:
        stmt = stmt.where(PriceAlert.product_id == product_id)

    if not evaluate_all:
        clauses = _owner_filter_clauses(PriceAlert, current_user, guest_session_id)
        if not clauses:
            return PriceAlertEvaluateResponse(
                evaluated_count=0,
                triggered_count=0,
                notifications_created=0,
                skipped_unavailable_prices=0,
                alerts=[],
            )
        stmt = stmt.where(*clauses)

    alerts = list(db.scalars(stmt).unique().all())
    now = datetime.now(timezone.utc)
    evaluated = 0
    triggered = 0
    notifs = 0
    unavailable = 0

    for alert in alerts:
        evaluated += 1
        did_trigger, did_notify, is_unavail = _evaluate_single_alert(db, alert, now)
        if did_trigger:
            triggered += 1
        if did_notify:
            notifs += 1
        if is_unavail:
            unavailable += 1

    db.flush()
    return PriceAlertEvaluateResponse(
        evaluated_count=evaluated,
        triggered_count=triggered,
        notifications_created=notifs,
        skipped_unavailable_prices=unavailable,
        alerts=[_alert_to_response(a) for a in alerts],
    )
