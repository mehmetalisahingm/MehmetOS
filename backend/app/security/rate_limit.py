from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self.events: dict[str, deque[float]] = defaultdict(deque)
        self.lock = Lock()

    def check(self, key: str) -> bool:
        now = monotonic()
        with self.lock:
            queue = self.events[key]
            while queue and queue[0] <= now - self.window_seconds:
                queue.popleft()
            if len(queue) >= self.limit:
                return False
            queue.append(now)
            return True


login_limiter = SlidingWindowLimiter(limit=5, window_seconds=60)
api_limiter = SlidingWindowLimiter(limit=120, window_seconds=60)


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def require_rate_limit(limiter: SlidingWindowLimiter) -> Callable[[Request], None]:
    def dependency(request: Request) -> None:
        if not limiter.check(client_key(request)):
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")

    return dependency

