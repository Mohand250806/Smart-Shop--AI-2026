"""Authentication and User repository/service operations."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.user import User
from schemas.auth import UserRegisterRequest, UserProfileUpdate
from utils.security import create_access_token, hash_password, verify_password


def register_user(db: Session, payload: UserRegisterRequest) -> tuple[User, str]:
    """Create a new user with hashed password and return (user, jwt_token)."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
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

    token = create_access_token(subject=user.id, email=user.email)
    return user, token


def authenticate_user(db: Session, email: str, password: str) -> tuple[User, str]:
    """Authenticate an existing user by email and password."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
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

    token = create_access_token(subject=user.id, email=user.email)
    return user, token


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
