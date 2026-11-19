import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import settings
from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimiterUnavailableError,
    RedisRateLimiter,
)


@pytest.fixture
def rate_limiter():

    client = Redis.from_url(
        settings["REDIS_URL"],
        decode_responses=True,
    )

    client.ping()

    key_prefix = f"test:docket:rate-limit:{uuid4().hex}"

    limiter = RedisRateLimiter(
        client=client,
        key_prefix=key_prefix,
    )

    yield limiter

    # Clean up only keys created by this test
    keys = list(client.scan_iter(match=f"{key_prefix}:*"))

    if keys:
        client.delete(*keys)

    client.close()


# TEST 1: First request is allowed
def test_first_request_is_allowed(rate_limiter):

    result = rate_limiter.consume(
        "register:ip:127.0.0.1",
        limit=5,
        window_seconds=900,
    )

    assert result.allowed is True
    assert result.limit == 5
    assert result.remaining == 4
    assert result.retry_after == 0


# TEST 2: Requests within limit are allowed
def test_requests_within_limit_are_allowed(rate_limiter):

    identifier = "register:ip:127.0.0.1"

    for _ in range(5):
        result = rate_limiter.consume(
            identifier,
            limit=5,
            window_seconds=900,
        )

        assert result.allowed is True

    assert result.remaining == 0


# TEST 3: Requests exceeding limit are blocked
def test_requests_exceeding_limit_are_blocked(rate_limiter):

    identifier = "register:ip:127.0.0.1"

    for _ in range(5):
        rate_limiter.consume(
            identifier,
            limit=5,
            window_seconds=900,
        )

    result = rate_limiter.consume(
        identifier,
        limit=5,
        window_seconds=900,
    )

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after > 0


# TEST 4: Different identifiers have independent counters
def test_different_identifiers_have_independent_counters(
    rate_limiter,
):

    first = rate_limiter.consume(
        "register:ip:127.0.0.1",
        limit=1,
        window_seconds=900,
    )

    second = rate_limiter.consume(
        "register:ip:127.0.0.2",
        limit=1,
        window_seconds=900,
    )

    assert first.allowed is True
    assert second.allowed is True


# TEST 5: Counter expires after its window
def test_counter_expires_after_window(rate_limiter):

    identifier = "test:expiration"

    first = rate_limiter.consume(
        identifier,
        limit=1,
        window_seconds=1,
    )

    assert first.allowed is True

    second = rate_limiter.consume(
        identifier,
        limit=1,
        window_seconds=1,
    )

    assert second.allowed is False

    # Wait for Redis expiration
    time.sleep(1.2)

    third = rate_limiter.consume(
        identifier,
        limit=1,
        window_seconds=1,
    )

    assert third.allowed is True
    assert third.remaining == 0


# TEST 6: Invalid arguments are rejected
@pytest.mark.parametrize(
    "identifier,limit,window_seconds",
    [
        ("", 5, 60),
        ("   ", 5, 60),
        ("test", 0, 60),
        ("test", -1, 60),
        ("test", 5, 0),
        ("test", 5, -1),
    ],
)
def test_invalid_arguments(
    identifier,
    limit,
    window_seconds,
):

    limiter = RedisRateLimiter(
        client=MagicMock(),
    )

    with pytest.raises(ValueError):
        limiter.consume(
            identifier,
            limit=limit,
            window_seconds=window_seconds,
        )


# TEST 7: Redis connection failure
def test_redis_connection_error():

    mock_client = MagicMock()

    mock_client.eval.side_effect = RedisConnectionError("Redis unavailable")

    limiter = RedisRateLimiter(
        client=mock_client,
    )

    with pytest.raises(RateLimiterUnavailableError):
        limiter.consume(
            "register:ip:127.0.0.1",
            limit=5,
            window_seconds=900,
        )


# TEST 8: Concurrent requests respect the limit
def test_concurrent_requests_respect_limit(rate_limiter):

    identifier = "register:concurrent-test"

    limit = 5

    def make_request(_):

        return rate_limiter.consume(
            identifier,
            limit=limit,
            window_seconds=60,
        )

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(make_request, range(20)))

    allowed_requests = sum(result.allowed for result in results)

    blocked_requests = sum(not result.allowed for result in results)

    assert allowed_requests == 5
    assert blocked_requests == 15
