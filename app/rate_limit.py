import time
from collections import defaultdict, deque
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.config import Settings, get_settings

WINDOW_SECONDS = 60.0


class RateLimiter:
    def __init__(self) -> None:
        self._events: defaultdict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        events = self._events[key]
        while events and current - events[0] >= WINDOW_SECONDS:
            events.popleft()
        if len(events) >= limit:
            return False
        events.append(current)
        return True

    def reset(self) -> None:
        self._events.clear()


limiter = RateLimiter()


def enforce_rate_limit(
    request: Request, settings: Annotated[Settings, Depends(get_settings)]
) -> None:
    ip = request.client.host if request.client else "unknown"
    if not limiter.allow(ip, settings.rate_limit_per_minute):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="demasiadas solicitudes, intenta de nuevo en un minuto",
        )
