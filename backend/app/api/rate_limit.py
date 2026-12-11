from collections import defaultdict, deque
from time import monotonic

from fastapi import HTTPException

_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(key: str, *, limit: int = 20, window: int = 60) -> None:
    now = monotonic()
    q = _BUCKETS[key]
    while q and q[0] <= now - window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(
            429,
            detail={
                "code": "rate_limit",
                "message_key": "rate_limit",
                "message": "Too many requests. Please wait a moment.",
            },
        )
    q.append(now)
