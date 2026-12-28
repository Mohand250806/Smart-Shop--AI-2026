"""Authentication, User repository, and safe guest-to-user data transfer operations."""

from datetime import timedelta
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config.settings import get_settings
from models.chat import ChatSession
from models.user import Notification, PriceAlert, User, Wishlist
from schemas.auth import GuestDataTransferSummary, UserProfileUpdate, UserRegisterRequest
from utils.security import create_access_token, hash_password, verify_password

REMEMBER_ME_EXPIRE_MINUTES = 60 * 24 * 30  # 30 days


def transfer_guest_data_to_user(
    db: Session,
    guest_session_id: Optional[str],
    user_id: int,
) -> GuestDataTransferSummary:
    """Safely migrate guest wishlist, price alerts, notifications, and chat sessions to an authenticated user."""
    summary = GuestDataTransferSummary()
    if not guest_session_id:
        return summary

    # 1. Wishlist items (respect unique (user_id, product_id))
    user_wish_product_ids = set(
        db.scalars(select(Wishlist.product_id).where(Wishlist.user_id == user_id)).all()
    )
    guest_wish_rows = list(
        db.scalars(
            select(Wishlist).where(
                Wishlist.user_id.is_(None),
                Wishlist.guest_session_id == guest_session_id,
            )
        ).all()
    )
    for row in guest_wish_rows:
        if row.product_id in user_wish_product_ids:
            db.delete(row)
        else:
            row.user_id = user_id
            row.guest_session_id = None
            user_wish_product_ids.add(row.product_id)
            summary.wishlist_transferred += 1

    # 2. Price alerts (skip exact duplicate active target on same product+store)
    guest_alerts = list(
        db.scalars(
            select(PriceAlert).where(
                PriceAlert.user_id.is_(None),
                PriceAlert.guest_session_id == guest_session_id,
            )
        ).all()
    )
    for alert in guest_alerts:
        dup_stmt = select(PriceAlert.id).where(
            PriceAlert.user_id == user_id,
            PriceAlert.product_id == alert.product_id,
            PriceAlert.is_active.is_(True),
            func.abs(PriceAlert.target_price - alert.target_price) < 0.01,
        )
        if alert.store_id is None:
            dup_stmt = dup_stmt.where(PriceAlert.store_id.is_(None))
        else:
            dup_stmt = dup_stmt.where(PriceAlert.store_id == alert.store_id)

        if alert.is_active and db.scalar(dup_stmt.limit(1)):
            db.delete(alert)
        else:
            alert.user_id = user_id
            alert.guest_session_id = None
            summary.price_alerts_transferred += 1

    # 3. Notifications (deduplicate by dedup_key if present)
    user_dedup_keys = {
        k
        for k in db.scalars(
            select(Notification.dedup_key).where(
                Notification.user_id == user_id,
                Notification.dedup_key.is_not(None),
            )
        ).all()
        if k
    }
    guest_notifs = list(
        db.scalars(
            select(Notification).where(
                Notification.user_id.is_(None),
                Notification.guest_session_id == guest_session_id,
            )
        ).all()
    )
    for notif in guest_notifs:
        if notif.dedup_key and notif.dedup_key in user_dedup_keys:
            db.delete(notif)
        else:
            notif.user_id = user_id
            notif.guest_session_id = None
            if notif.dedup_key:
                user_dedup_keys.add(notif.dedup_key)
            summary.notifications_transferred += 1

    # 4. Chat sessions
    guest_chats = list(
        db.scalars(
            select(ChatSession).where(
                ChatSession.user_id.is_(None),
                ChatSession.guest_session_id == guest_session_id,
            )
        ).all()
    )
    for chat in guest_chats:
        chat.user_id = user_id
        chat.guest_session_id = None
        summary.chat_sessions_transferred += 1

    db.flush()
    return summary


def register_user(
    db: Session,
    payload: UserRegisterRequest,
    guest_session_id: Optional[str] = None,
) -> tuple[User, str, int, GuestDataTransferSummary]:
    """Create a new user with bcrypt-hashed password, migrate guest data, and issue JWT."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        preferred_currency=payload.preferred_currency.upper(),
        budget_preference=payload.budget_preference,
    )
    db.add(user)
    db.flush()
    db.refresh(user)

    transferred = transfer_guest_data_to_user(db, guest_session_id, user.id)
    expires_minutes = get_settings().access_token_expire_minutes
    token = create_access_token(
        subject=user.id,
        email=user.email,
        expires_delta=timedelta(minutes=expires_minutes),
    )
    return user, token, expires_minutes, transferred


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    remember_me: bool = False,
    guest_session_id: Optional[str] = None,
) -> tuple[User, str, int, GuestDataTransferSummary]:
    """Authenticate an existing user by email and password, migrate guest data, and issue JWT."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is deactivated.",
        )

    transferred = transfer_guest_data_to_user(db, guest_session_id, user.id)
    expires_minutes = (
        REMEMBER_ME_EXPIRE_MINUTES if remember_me else get_settings().access_token_expire_minutes
    )
    token = create_access_token(
        subject=user.id,
        email=user.email,
        expires_delta=timedelta(minutes=expires_minutes),
    )
    return user, token, expires_minutes, transferred


def update_user_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    """Update authenticated user's profile preferences."""
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_currency is not None:
        user.preferred_currency = payload.preferred_currency.upper()
    if payload.budget_preference is not None:
        user.budget_preference = payload.budget_preference
    db.add(user)
    db.flush()
    db.refresh(user)
    return user
