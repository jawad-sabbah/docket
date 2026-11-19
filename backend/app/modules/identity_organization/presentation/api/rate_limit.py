from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, Response, status

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimiterUnavailableError,
    RedisRateLimiter,
)
from app.infrastructure.redis.connection import redis_client

# Create one reusable rate limiter using the shared Redis client.
_rate_limiter = RedisRateLimiter(
    client=redis_client,
)


def get_rate_limiter() -> RedisRateLimiter:
    return _rate_limiter


def rate_limit_by_ip(
    *,
    scope: str,
    limit: int,
    window_seconds: int,
) -> Callable:

    if not scope:
        raise ValueError("Rate limit scope is required.")

    if limit <= 0 or window_seconds <= 0:
        raise ValueError("Rate limit configuration must be positive.")

    def dependency(
        request: Request,
        response: Response,
        limiter: RedisRateLimiter = Depends(get_rate_limiter),
    ) -> None:

        # 1. Obtain client IP
        client_ip = request.client.host if request.client is not None else "unknown"

        # 2. Create scoped identifier
        identifier = f"{scope}:ip:{client_ip}"

        # 3. Check rate limit
        try:
            decision = limiter.consume(
                identifier,
                limit=limit,
                window_seconds=window_seconds,
            )

        except RateLimiterUnavailableError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Rate limiting service is temporarily unavailable.",
            )

        # 4. Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(decision.limit)

        response.headers["X-RateLimit-Remaining"] = str(decision.remaining)

        # 5. Reject requests exceeding the limit
        if not decision.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={
                    "Retry-After": str(max(decision.retry_after, 1)),
                    "X-RateLimit-Limit": str(decision.limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

    return dependency


def enforce_rate_limit(
    limiter: RedisRateLimiter,
    identifier: str,
    *,
    limit: int,
    window_seconds: int,
    response: Response,
    header_prefix: str = "",
) -> None:

    try:
        decision = limiter.consume(
            identifier,
            limit=limit,
            window_seconds=window_seconds,
        )

    except RateLimiterUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limiting service is temporarily unavailable.",
        )

    limit_header = f"X-RateLimit-{header_prefix}Limit"
    remaining_header = f"X-RateLimit-{header_prefix}Remaining"

    response.headers[limit_header] = str(decision.limit)
    response.headers[remaining_header] = str(decision.remaining)

    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={
                "Retry-After": str(max(decision.retry_after, 1)),
                limit_header: str(decision.limit),
                remaining_header: "0",
            },
        )
