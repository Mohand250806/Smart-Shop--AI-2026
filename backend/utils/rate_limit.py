"""In-memory sliding-window rate limiter dependency for FastAPI routes."""

import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request, status

from config.settings import get_settings


class SlidingWindowRateLimiter:
    """Thread-safe per-client sliding-window rate limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            timestamps = self._hits[key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if len(timestamps) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                )
            timestamps.append(now)


rate_limiter = SlidingWindowRateLimiter()


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing configured per-minute client limits."""
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(
        key=f"{client_host}:{request.url.path}",
        limit=settings.rate_limit_requests_per_minute,
    )
