"""Redis-backed rate limiter using sliding window algorithm."""
from __future__ import annotations

import time

import redis.asyncio as aioredis
import structlog
from fastapi import HTTPException, Request, status

from app.config import settings

log = structlog.get_logger(__name__)


class RateLimiter:
    """Sliding window rate limiter backed by Redis."""

    def __init__(
        self,
        redis: aioredis.Redis,
        max_requests: int,
        window_seconds: int,
        key_prefix: str = "rate_limit",
    ) -> None:
        self._redis = redis
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._key_prefix = key_prefix

    async def is_allowed(self, identifier: str) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        Returns (allowed: bool, remaining: int).
        """
        key = f"{self._key_prefix}:{identifier}"
        now = time.time()
        window_start = now - self._window_seconds

        pipeline = self._redis.pipeline()
        # Remove requests outside the window
        pipeline.zremrangebyscore(key, 0, window_start)
        # Count requests in window
        pipeline.zcard(key)
        # Add current request
        pipeline.zadd(key, {str(now): now})
        # Set expiry
        pipeline.expire(key, self._window_seconds + 1)
        results = await pipeline.execute()

        count = results[1]
        if count >= self._max_requests:
            return False, 0
        return True, self._max_requests - count - 1

    async def enforce(self, identifier: str) -> None:
        """Raise HTTP 429 if rate limit is exceeded."""
        allowed, remaining = await self.is_allowed(identifier)
        if not allowed:
            log.warning("rate_limit_exceeded", identifier=identifier)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry later.",
                headers={
                    "Retry-After": str(self._window_seconds),
                    "X-RateLimit-Limit": str(self._max_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )


def get_client_identifier(request: Request) -> str:
    """Extract a unique identifier for the client (user ID or IP)."""
    # Prefer user ID from token if available
    if hasattr(request.state, "user_id"):
        return f"user:{request.state.user_id}"
    # Fall back to IP
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return f"ip:{forwarded_for.split(',')[0].strip()}"
    return f"ip:{request.client.host if request.client else 'unknown'}"
