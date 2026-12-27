"""Password hashing (bcrypt), JWT token management, and FastAPI auth dependencies."""

from datetime import datetime, timedelta, timezone
import secrets
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from config.settings import get_settings
from database.session import get_db
from models.user import User

bearer_scheme = HTTPBearer(auto_error=False)
GUEST_SESSION_COOKIE = "smart_shop_guest_session"


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(subject: int, email: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed HS256 JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {
        "sub": str(subject),
        "email": email,
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
        ) from exc


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return authenticated User if valid Bearer access JWT is provided, otherwise None."""
    if not credentials or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload.get("typ") == "guest":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token type.",
        )
    user_id = payload.get("sub")
    if not user_id:
        return None
    try:
        parsed_uid = int(user_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
        ) from exc
    user = db.get(User, parsed_uid)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or missing.",
        )
    return user


def get_current_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    """Require an authenticated active User."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def create_guest_session_token(guest_id: str) -> str:
    """Create a signed server-verified JWT token for an anonymous guest session."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "gid": guest_id,
        "typ": "guest",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=30)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def extract_guest_session_id(request: Request) -> Optional[str]:
    """Read and cryptographically verify the HttpOnly guest session cookie."""
    raw_cookie = request.cookies.get(GUEST_SESSION_COOKIE)
    if not raw_cookie:
        return None
    settings = get_settings()
    try:
        payload = jwt.decode(raw_cookie, settings.secret_key, algorithms=[settings.algorithm])
        if payload.get("typ") != "guest":
            return None
        gid = payload.get("gid")
        return str(gid) if gid else None
    except jwt.InvalidTokenError:
        return None


def ensure_guest_session_cookie(request: Request, response: Response) -> str:
    """Return existing verified guest ID or issue a new signed HttpOnly cookie."""
    existing = extract_guest_session_id(request)
    if existing:
        return existing

    settings = get_settings()
    guest_id = secrets.token_urlsafe(32)
    token = create_guest_session_token(guest_id)
    is_prod = not settings.debug
    response.set_cookie(
        key=GUEST_SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="none" if is_prod else "lax",
        secure=is_prod,
        max_age=60 * 60 * 24 * 30,
        path="/",
    )
    return guest_id
