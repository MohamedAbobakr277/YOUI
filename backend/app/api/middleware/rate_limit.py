from collections import defaultdict, deque
import threading
import time
from typing import Callable

from fastapi import HTTPException, Request, status

from app.config.settings import get_settings


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by scope and client IP."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        if max_requests <= 0 or window_seconds <= 0:
            return True, 0

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


_auth_rate_limiter = SlidingWindowRateLimiter()


def reset_rate_limiter() -> None:
    """Clear recorded rate-limit buckets (for isolated test suites)."""
    _auth_rate_limiter.reset()


def rate_limit_auth(scope: str) -> Callable[[Request], None]:
    """FastAPI dependency enforcing per-IP rate limits on auth endpoints."""

    def _dependency(request: Request) -> None:
        settings = get_settings()
        client_ip = request.client.host if request.client and request.client.host else "unknown"
        allowed, retry_after = _auth_rate_limiter.check(
            key=f"{scope}:{client_ip}",
            max_requests=settings.auth_rate_limit_max_requests,
            window_seconds=settings.auth_rate_limit_window_seconds,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many authentication attempts. Please try again later.",
                    }
                },
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
