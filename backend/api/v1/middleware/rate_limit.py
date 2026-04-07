import time
from collections import defaultdict
from fastapi import Request, HTTPException, status

# Simple in-process sliding window rate limiter
# For multi-worker deployments, swap this for a Redis-backed implementation
_request_counts: dict[str, list[float]] = defaultdict(list)

RATE_LIMIT = 60       # requests
WINDOW_SECONDS = 60   # per minute


async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window_start = now - WINDOW_SECONDS

    # Prune old timestamps
    _request_counts[client_ip] = [
        t for t in _request_counts[client_ip] if t > window_start
    ]

    if len(_request_counts[client_ip]) >= RATE_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again in a minute.",
        )

    _request_counts[client_ip].append(now)
    return await call_next(request)
