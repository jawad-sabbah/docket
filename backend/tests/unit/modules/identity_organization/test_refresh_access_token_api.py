
import pytest

from fastapi.testclient import TestClient

from app.main import app

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
    RateLimiterUnavailableError,
)

from app.modules.identity_organization.application.dto.auth_dto import (
    RefreshAccessTokenOutput,
)

from app.modules.identity_organization.domain.exceptions import (
    InactiveUserError,
    EmailNotVerifiedError,
)
from app.modules.identity_organization.application.exceptions import (
       InvalidRefreshTokenError,
)

from app.modules.identity_organization.presentation.api.dependencies import (
    get_refresh_access_token,
)

from app.modules.identity_organization.presentation.api.auth_router import (
    REFRESH_TOKEN_COOKIE_NAME,
    refresh_rate_limit,
)

from app.modules.identity_organization.presentation.api.rate_limit import (
    get_rate_limiter,
)


# Generic error message
GENERIC_ERROR = (
    "Refresh token is invalid or expired. Please sign in again."
)


# Fake Refresh Use Case
class FakeRefreshAccessToken:

    def __init__(self, error=None):

        self.error = error
        self.received_data = None
        self.calls = 0

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return RefreshAccessTokenOutput(
            access_token="new-access-jwt",
            refresh_token="new-refresh-token",
            expires_in=900,
            refresh_token_expires_in=1728000,
        )


# Fake Rate Limiter
class FakeRateLimiter:

    def __init__(self, error=None):

        self.error = error
        self.calls = []

    def consume(
        self,
        identifier,
        *,
        limit,
        window_seconds,
    ):

        self.calls.append({
            "identifier": identifier,
            "limit": limit,
            "window_seconds": window_seconds,
        })

        if self.error is not None:
            raise self.error

        return RateLimitDecision(
            allowed=False,
            limit=limit,
            remaining=0,
            retry_after=60,
        )


# Test Client Fixture
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    # Bypass real IP rate limiting in API unit tests
    app.dependency_overrides[
        refresh_rate_limit
    ] = lambda: None

    # Avoid constructing the real use case
    app.dependency_overrides[
        get_refresh_access_token
    ] = lambda: FakeRefreshAccessToken()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Refresh Use Case
def override_refresh_use_case(fake_use_case):

    app.dependency_overrides[
        get_refresh_access_token
    ] = lambda: fake_use_case


# TEST 1: Successful token refresh
def test_refresh_access_token_success(client):

    fake_use_case = FakeRefreshAccessToken()

    override_refresh_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "old-refresh-token",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body == {
        "access_token": "new-access-jwt",
        "token_type": "Bearer",
        "expires_in": 900,
    }

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.refresh_token == (
        "old-refresh-token"
    )

    # Check the new refresh cookie
    cookie = response.headers["set-cookie"]

    assert "new-refresh-token" in cookie
    assert "httponly" in cookie.lower()
    assert "path=/api/v1/auth" in cookie.lower()
    assert "max-age=1728000" in cookie.lower()

    # Refresh token must not appear in JSON
    assert "refresh_token" not in body


# TEST 2: Missing refresh cookie
def test_refresh_access_token_missing_cookie(client):

    fake_use_case = FakeRefreshAccessToken()

    override_refresh_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/refresh",
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == (
        "INVALID_REFRESH_TOKEN"
    )

    assert response.json()["error"]["message"] == GENERIC_ERROR

    # Use case should not execute
    assert fake_use_case.calls == 0

    # Invalid cookie must be cleared
    assert "max-age=0" in (
        response.headers["set-cookie"].lower()
    )


# TEST 3: Invalid refresh token
def test_refresh_access_token_invalid_token(client):

    fake_use_case = FakeRefreshAccessToken(
        error=InvalidRefreshTokenError(
            "Refresh token is invalid or expired."
        )
    )

    override_refresh_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "invalid-token",
        },
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == (
        "INVALID_REFRESH_TOKEN"
    )

    assert fake_use_case.calls == 1

    assert "max-age=0" in (
        response.headers["set-cookie"].lower()
    )


# TEST 4: Inactive user
def test_refresh_access_token_inactive_user(client):

    fake_use_case = FakeRefreshAccessToken(
        error=InactiveUserError(
            "Your account is inactive."
        )
    )

    override_refresh_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "old-refresh-token",
        },
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == (
        "INVALID_REFRESH_TOKEN"
    )

    assert "max-age=0" in (
        response.headers["set-cookie"].lower()
    )


# TEST 5: Email not verified
def test_refresh_access_token_email_not_verified(client):

    fake_use_case = FakeRefreshAccessToken(
        error=EmailNotVerifiedError(
            "Email is not verified."
        )
    )

    override_refresh_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "old-refresh-token",
        },
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == (
        "INVALID_REFRESH_TOKEN"
    )

    assert "max-age=0" in (
        response.headers["set-cookie"].lower()
    )


# TEST 6: Refresh rate limit exceeded
def test_refresh_rate_limit_returns_429(client):

    # Remove the IP limiter override
    app.dependency_overrides.pop(refresh_rate_limit)

    limiter = FakeRateLimiter()

    app.dependency_overrides[get_rate_limiter] = (
        lambda: limiter
    )

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "old-refresh-token",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "60"

    assert len(limiter.calls) == 1

    assert limiter.calls[0]["limit"] == 10

    assert limiter.calls[0]["window_seconds"] == 3600


# TEST 7: Redis unavailable
def test_refresh_redis_unavailable_returns_503(client):

    # Remove the IP limiter override
    app.dependency_overrides.pop(refresh_rate_limit)

    limiter = FakeRateLimiter(
        error=RateLimiterUnavailableError(
            "Redis unavailable."
        )
    )

    app.dependency_overrides[get_rate_limiter] = (
        lambda: limiter
    )

    response = client.post(
        "/api/v1/auth/refresh",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "old-refresh-token",
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Rate limiting service is temporarily unavailable."
    )

    assert len(limiter.calls) == 1
