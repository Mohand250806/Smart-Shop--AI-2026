"""Authentication and user profile API routes."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from config.settings import get_settings
from database.session import get_db
from models.user import User
from schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdate,
    UserRegisterRequest,
    UserResponse,
)
from schemas.common import MessageResponse
from services.auth_service import authenticate_user, register_user, update_user_profile
from utils.rate_limit import enforce_rate_limit
from utils.security import (
    GUEST_SESSION_COOKIE,
    extract_guest_session_id,
    get_current_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
def register(
    payload: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Register a new SMART SHOP user, migrate any guest shopping data, and issue a bearer JWT."""
    guest_id = extract_guest_session_id(request)
    user, token, expires_minutes, transferred = register_user(db, payload, guest_session_id=guest_id)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=expires_minutes,
        user=UserResponse.model_validate(user),
        guest_data_transferred=transferred,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def login(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticate with email and password, migrate any guest shopping data, and issue a bearer JWT."""
    guest_id = extract_guest_session_id(request)
    user, token, expires_minutes, transferred = authenticate_user(
        db,
        payload.email,
        payload.password,
        remember_me=payload.remember_me,
        guest_session_id=guest_id,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=expires_minutes,
        user=UserResponse.model_validate(user),
        guest_data_transferred=transferred,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response):
    """End session cleanly by clearing any signed guest session cookie on the client."""
    is_prod = not get_settings().debug
    response.delete_cookie(
        key=GUEST_SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="none" if is_prod else "lax",
        secure=is_prod,
    )
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.put("/me", response_model=UserResponse)
def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile preferences."""
    updated = update_user_profile(db, current_user, payload)
    return UserResponse.model_validate(updated)
