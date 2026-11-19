import hashlib
from dataclasses import dataclass

from redis import Redis
from redis.exceptions import RedisError


class RateLimiterUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class RedisRateLimiter:
    _CONSUME_SCRIPT = """
    local current = redis.call("INCR", KEYS[1])

    local ttl = redis.call("TTL", KEYS[1])

    if current == 1 or ttl < 0 then
        redis.call("EXPIRE", KEYS[1], ARGV[1])
        ttl = tonumber(ARGV[1])
    end

    local limit = tonumber(ARGV[2])

    local remaining = limit - current

    if remaining < 0 then
        remaining = 0
    end

    local allowed = 1

    if current > limit then
        allowed = 0
    end

    return {allowed, remaining, ttl}
    """

    def __init__(
        self,
        client: Redis,
        key_prefix: str = "docket:rate-limit",
    ):

        if not key_prefix:
            raise ValueError("Key prefix cannot be empty.")

        self._client = client
        self._key_prefix = key_prefix.rstrip(":")

    def consume(
        self,
        identifier: str,
        *,
        limit: int,
        window_seconds: int,
    ) -> RateLimitDecision:

        # 1. Validate arguments
        if not identifier or not identifier.strip():
            raise ValueError("Identifier cannot be empty.")

        if limit <= 0:
            raise ValueError("Limit must be positive.")

        if window_seconds <= 0:
            raise ValueError("Window must be positive.")

        # 2. Hash identifier to avoid storing PII in Redis keys
        identifier_hash = hashlib.sha256(identifier.encode("utf-8")).hexdigest()

        redis_key = f"{self._key_prefix}:{identifier_hash}"

        # 3. Execute atomic Redis operation
        try:
            result = self._client.eval(
                self._CONSUME_SCRIPT,
                1,
                redis_key,
                window_seconds,
                limit,
            )

        except RedisError as exc:
            raise RateLimiterUnavailableError(
                "Rate limiting service is unavailable."
            ) from exc

        # 4. Interpret Redis result
        allowed, remaining, retry_after = map(
            int,
            result,
        )

        # 5. Return decision
        return RateLimitDecision(
            allowed=bool(allowed),
            limit=limit,
            remaining=remaining,
            retry_after=(0 if allowed else max(retry_after, 1)),
        )
