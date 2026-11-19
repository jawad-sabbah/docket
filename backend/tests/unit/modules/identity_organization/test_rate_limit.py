import pytest
from fastapi import HTTPException, Request, Response

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
    RateLimiterUnavailableError,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    rate_limit_by_ip,
)


# Fake Rate Limiter
class FakeRateLimiter:
    def __init__(self, decision=None, error=None):

        self.decision = decision
        self.error = error
        self.calls = []

    def consume(
        self,
        identifier,
        *,
        limit,
        window_seconds,
    ):

        self.calls.append(
            {
                "identifier": identifier,
                "limit": limit,
                "window_seconds": window_seconds,
            }
        )

        if self.error:
            raise self.error

        return self.decision


# Helper: Create Request
def create_request(client=("127.0.0.1", 54321)):

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/test",
        "raw_path": b"/test",
        "query_string": b"",
        "headers": [],
        "server": ("testserver", 80),
    }

    if client is not None:
        scope["client"] = client

    return Request(scope)


# TEST 1: Request within limit is allowed
def test_request_within_limit_is_allowed():

    limiter = FakeRateLimiter(
        decision=RateLimitDecision(
            allowed=True,
            limit=5,
            remaining=4,
            retry_after=0,
        )
    )

    dependency = rate_limit_by_ip(
        scope="register",
        limit=5,
        window_seconds=900,
    )

    request = create_request()
    response = Response()

    result = dependency(
        request,
        response,
        limiter,
    )

    assert result is None

    assert response.headers["X-RateLimit-Limit"] == "5"
    assert response.headers["X-RateLimit-Remaining"] == "4"

    assert limiter.calls[0]["identifier"] == ("register:ip:127.0.0.1")

    assert limiter.calls[0]["limit"] == 5
    assert limiter.calls[0]["window_seconds"] == 900


# TEST 2: Request exceeding limit returns 429
def test_request_exceeding_limit_returns_429():

    limiter = FakeRateLimiter(
        decision=RateLimitDecision(
            allowed=False,
            limit=5,
            remaining=0,
            retry_after=120,
        )
    )

    dependency = rate_limit_by_ip(
        scope="register",
        limit=5,
        window_seconds=900,
    )

    request = create_request()
    response = Response()

    with pytest.raises(HTTPException) as exc_info:
        dependency(
            request,
            response,
            limiter,
        )

    assert exc_info.value.status_code == 429

    assert exc_info.value.headers["Retry-After"] == "120"

    assert exc_info.value.headers["X-RateLimit-Limit"] == "5"

    assert exc_info.value.headers["X-RateLimit-Remaining"] == "0"


# TEST 3: Redis unavailable returns 503
def test_redis_unavailable_returns_503():

    limiter = FakeRateLimiter(error=RateLimiterUnavailableError("Redis unavailable."))

    dependency = rate_limit_by_ip(
        scope="register",
        limit=5,
        window_seconds=900,
    )

    request = create_request()
    response = Response()

    with pytest.raises(HTTPException) as exc_info:
        dependency(
            request,
            response,
            limiter,
        )

    assert exc_info.value.status_code == 503

    assert exc_info.value.detail == (
        "Rate limiting service is temporarily unavailable."
    )


# TEST 4: Different scopes have independent identifiers
def test_different_scopes_have_independent_identifiers():

    limiter = FakeRateLimiter(
        decision=RateLimitDecision(
            allowed=True,
            limit=5,
            remaining=4,
            retry_after=0,
        )
    )

    register_dependency = rate_limit_by_ip(
        scope="register",
        limit=5,
        window_seconds=900,
    )

    verification_dependency = rate_limit_by_ip(
        scope="verify-email",
        limit=10,
        window_seconds=900,
    )

    request = create_request()

    register_dependency(
        request,
        Response(),
        limiter,
    )

    verification_dependency(
        request,
        Response(),
        limiter,
    )

    first_identifier = limiter.calls[0]["identifier"]
    second_identifier = limiter.calls[1]["identifier"]

    assert first_identifier != second_identifier

    assert first_identifier.startswith("register:ip:")

    assert second_identifier.startswith("verify-email:ip:")


# TEST 5: Missing client information uses unknown
def test_missing_client_information():

    limiter = FakeRateLimiter(
        decision=RateLimitDecision(
            allowed=True,
            limit=5,
            remaining=4,
            retry_after=0,
        )
    )

    dependency = rate_limit_by_ip(
        scope="register",
        limit=5,
        window_seconds=900,
    )

    request = create_request(client=None)

    dependency(
        request,
        Response(),
        limiter,
    )

    assert limiter.calls[0]["identifier"] == ("register:ip:unknown")


# TEST 6: Invalid rate-limit configuration
@pytest.mark.parametrize(
    "scope,limit,window_seconds",
    [
        ("", 5, 60),
        ("register", 0, 60),
        ("register", 5, 0),
    ],
)
def test_invalid_rate_limit_configuration(
    scope,
    limit,
    window_seconds,
):

    with pytest.raises(ValueError):
        rate_limit_by_ip(
            scope=scope,
            limit=limit,
            window_seconds=window_seconds,
        )
