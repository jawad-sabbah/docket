import pytest
from fastapi.testclient import TestClient

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
    RateLimiterUnavailableError,
)
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    ForgotPasswordOutput,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidEmailAddressError,
)
from app.modules.identity_organization.presentation.api.auth_router import (
    forgot_password_rate_limit,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_forgot_password,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    get_rate_limiter,
)

GENERIC_MESSAGE = (
    "If an account with this email exists, password reset instructions will be sent."
)


# Fake Forgot Password Use Case
class FakeForgotPassword:
    def __init__(self, error=None):

        self.error = error
        self.received_data = None
        self.calls = 0

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return ForgotPasswordOutput(
            message=GENERIC_MESSAGE,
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

        self.calls.append(
            {
                "identifier": identifier,
                "limit": limit,
                "window_seconds": window_seconds,
            }
        )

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

    # Bypass real Redis rate limiting in API unit tests
    app.dependency_overrides[forgot_password_rate_limit] = lambda: None

    # Avoid constructing real dependencies
    app.dependency_overrides[get_forgot_password] = lambda: FakeForgotPassword()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Forgot Password Use Case
def override_forgot_password(fake_use_case):

    app.dependency_overrides[get_forgot_password] = lambda: fake_use_case


# TEST 1: Successful forgot password request
def test_forgot_password_success(client):

    fake_use_case = FakeForgotPassword()

    override_forgot_password(fake_use_case)

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": GENERIC_MESSAGE,
    }

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.email == ("sarah@example.com")


# TEST 2: Response does not reveal account existence
def test_forgot_password_response_is_generic(client):

    fake_use_case = FakeForgotPassword()

    override_forgot_password(fake_use_case)

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "unknown@example.com",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": GENERIC_MESSAGE,
    }

    assert "email_exists" not in response.json()

    assert "reset_token" not in response.json()

    assert "email_sent" not in response.json()


# TEST 3: Invalid email
def test_forgot_password_invalid_email(client):

    fake_use_case = FakeForgotPassword(
        error=InvalidEmailAddressError("Invalid email address.")
    )

    override_forgot_password(fake_use_case)

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "invalid-email",
        },
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == ("INVALID_EMAIL")


# TEST 4: Missing email
def test_forgot_password_missing_email(client):

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={},
    )

    assert response.status_code == 422


# TEST 5: Empty email
def test_forgot_password_empty_email(client):

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "",
        },
    )

    assert response.status_code == 422


# TEST 6: Extra fields rejected
def test_forgot_password_extra_fields(client):

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "sarah@example.com",
            "user_id": "123",
        },
    )

    assert response.status_code == 422


# TEST 7: Forgot password rate limit exceeded
def test_forgot_password_rate_limit_returns_429(client):

    app.dependency_overrides.pop(forgot_password_rate_limit)

    limiter = FakeRateLimiter()

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "60"

    assert len(limiter.calls) == 1

    assert limiter.calls[0]["limit"] == 5

    assert limiter.calls[0]["window_seconds"] == 3600


# TEST 8: Redis unavailable
def test_forgot_password_redis_unavailable_returns_503(client):

    app.dependency_overrides.pop(forgot_password_rate_limit)

    limiter = FakeRateLimiter(error=RateLimiterUnavailableError("Redis unavailable."))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/forgot-password",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Rate limiting service is temporarily unavailable."
    )

    assert len(limiter.calls) == 1
