import pytest
from fastapi.testclient import TestClient

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
    RateLimiterUnavailableError,
)
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    ResetPasswordOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidPasswordResetTokenError,
)
from app.modules.identity_organization.presentation.api.auth_router import (
    reset_password_rate_limit,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_reset_password,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    get_rate_limiter,
)

SUCCESS_MESSAGE = "Your password has been reset successfully. You can now sign in."


# Fake Reset Password Use Case
class FakeResetPassword:
    def __init__(self, error=None):

        self.error = error
        self.received_data = None
        self.calls = 0

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return ResetPasswordOutput(
            message=SUCCESS_MESSAGE,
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

    # Bypass real Redis rate limiting
    app.dependency_overrides[reset_password_rate_limit] = lambda: None

    # Avoid constructing the real use case
    app.dependency_overrides[get_reset_password] = lambda: FakeResetPassword()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Reset Password Use Case
def override_reset_password(fake_use_case):

    app.dependency_overrides[get_reset_password] = lambda: fake_use_case


# TEST 1: Successful password reset
def test_reset_password_success(client):

    fake_use_case = FakeResetPassword()

    override_reset_password(fake_use_case)

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": SUCCESS_MESSAGE,
    }

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.token == ("valid-reset-token")

    assert fake_use_case.received_data.new_password == ("MyNewStrongPassword123!")

    # No sensitive data in response
    assert "token" not in response.json()

    assert "password" not in response.json()


# TEST 2: Invalid reset token
def test_reset_password_invalid_token(client):

    fake_use_case = FakeResetPassword(
        error=InvalidPasswordResetTokenError(
            "Password reset token is invalid or expired."
        )
    )

    override_reset_password(fake_use_case)

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "invalid-token",
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == ("INVALID_PASSWORD_RESET_TOKEN")

    assert response.json()["error"]["message"] == (
        "Password reset token is invalid or expired."
    )

    assert fake_use_case.calls == 1


# TEST 3: Missing token
def test_reset_password_missing_token(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 422


# TEST 4: Empty token
def test_reset_password_empty_token(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "",
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 422


# TEST 5: Missing new password
def test_reset_password_missing_password(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
        },
    )

    assert response.status_code == 422


# TEST 6: Password below minimum length
def test_reset_password_short_password(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "Short123!",
        },
    )

    assert response.status_code == 422


# TEST 7: Password exceeding maximum length
def test_reset_password_long_password(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "A" * 129,
        },
    )

    assert response.status_code == 422


# TEST 8: Extra fields rejected
def test_reset_password_extra_fields(client):

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "MyNewStrongPassword123!",
            "user_id": "123",
        },
    )

    assert response.status_code == 422


# TEST 9: Reset password rate limit exceeded
def test_reset_password_rate_limit_returns_429(client):

    app.dependency_overrides.pop(reset_password_rate_limit)

    limiter = FakeRateLimiter()

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "60"

    assert len(limiter.calls) == 1

    assert limiter.calls[0]["limit"] == 10

    assert limiter.calls[0]["window_seconds"] == 3600


# TEST 10: Redis unavailable
def test_reset_password_redis_unavailable_returns_503(client):

    app.dependency_overrides.pop(reset_password_rate_limit)

    limiter = FakeRateLimiter(error=RateLimiterUnavailableError("Redis unavailable."))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "MyNewStrongPassword123!",
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Rate limiting service is temporarily unavailable."
    )

    assert len(limiter.calls) == 1
