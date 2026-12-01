from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
)
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    VerifyEmailOutput,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidVerificationTokenError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_verify_email,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    get_rate_limiter,
)


class AllowAllRateLimiter:
    def consume(
        self,
        identifier,
        *,
        limit,
        window_seconds,
    ):

        return RateLimitDecision(
            allowed=True,
            limit=limit,
            remaining=limit - 1,
            retry_after=0,
        )


class FakeVerifyEmail:
    def __init__(self, should_fail=False):
        self.should_fail = should_fail

    def execute(self, data):

        if self.should_fail:
            raise InvalidVerificationTokenError(
                "Verification token is invalid or expired."
            )

        return VerifyEmailOutput(
            user_id=uuid4(),
            email="sarah@example.com",
            email_verified_at=datetime.now(timezone.utc),
        )


@pytest.fixture
def client():

    app.dependency_overrides.clear()

    # Use fake Redis rate limiter
    app.dependency_overrides[get_rate_limiter] = lambda: AllowAllRateLimiter()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_verify_email_success(client):

    fake_use_case = FakeVerifyEmail()

    app.dependency_overrides[get_verify_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/confirm",
        json={
            "token": "raw-verification-token",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["email"] == "sarah@example.com"
    assert result["user_id"] is not None
    assert result["email_verified_at"] is not None


def test_verify_email_invalid_token(client):

    fake_use_case = FakeVerifyEmail(
        should_fail=True,
    )

    app.dependency_overrides[get_verify_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/confirm",
        json={
            "token": "invalid-token",
        },
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == ("INVALID_VERIFICATION_TOKEN")


def test_verify_email_missing_token(client):

    response = client.post(
        "/api/v1/auth/email-verification/confirm",
        json={},
    )

    assert response.status_code == 422
