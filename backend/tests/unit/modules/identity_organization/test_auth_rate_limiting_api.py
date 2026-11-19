import pytest
from fastapi.testclient import TestClient

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RateLimitDecision,
    RateLimiterUnavailableError,
)
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    ResendVerificationEmailOutput,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_resend_verification_email,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    get_rate_limiter,
)


class FakeResendVerificationEmail:
    def execute(self, data):

        return ResendVerificationEmailOutput(
            message=(
                "If an eligible account exists, a verification email will be sent."
            )
        )


# Fake Rate Limiter
class FakeRateLimiter:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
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

        if self.outcomes:
            outcome = self.outcomes.pop(0)

            if isinstance(outcome, Exception):
                raise outcome

            return outcome

        return RateLimitDecision(
            allowed=True,
            limit=limit,
            remaining=max(limit - 1, 0),
            retry_after=0,
        )


# Test Client
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    app.dependency_overrides[get_resend_verification_email] = lambda: (
        FakeResendVerificationEmail()
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Create denied decision
def denied_decision(limit, retry_after=60):

    return RateLimitDecision(
        allowed=False,
        limit=limit,
        remaining=0,
        retry_after=retry_after,
    )


# TEST 1: Registration IP limit
def test_registration_rate_limit_returns_429(client):

    limiter = FakeRateLimiter(denied_decision(5, 120))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jawad Sabbah",
            "email": "jawad@example.com",
            "password": "DocketStrongPassword2026!",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "120"

    assert response.headers["X-RateLimit-Limit"] == "5"

    assert response.headers["X-RateLimit-Remaining"] == "0"

    assert len(limiter.calls) == 1


# TEST 2: Email confirmation IP limit
def test_email_confirmation_rate_limit_returns_429(client):

    limiter = FakeRateLimiter(denied_decision(10, 90))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/email-verification/confirm",
        json={
            "token": "some-verification-token",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "90"

    assert response.headers["X-RateLimit-Limit"] == "10"

    assert len(limiter.calls) == 1


# TEST 3: Resend IP limit
def test_resend_ip_rate_limit_returns_429(client):

    limiter = FakeRateLimiter(denied_decision(10, 300))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "300"

    assert response.headers["X-RateLimit-Limit"] == "10"

    assert len(limiter.calls) == 1


# TEST 4: Resend email-based limit
def test_resend_email_rate_limit_returns_429(client):

    limiter = FakeRateLimiter(
        # First call: IP limit passes
        RateLimitDecision(
            allowed=True,
            limit=10,
            remaining=9,
            retry_after=0,
        ),
        # Second call: email limit fails
        denied_decision(3, 1800),
    )

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 429

    assert response.headers["Retry-After"] == "1800"

    assert response.headers["X-RateLimit-Email-Limit"] == "3"

    assert response.headers["X-RateLimit-Email-Remaining"] == "0"

    assert len(limiter.calls) == 2

    assert limiter.calls[1]["identifier"] == ("resend:email:sarah@example.com")


# TEST 5: Redis unavailable during IP check
def test_redis_unavailable_during_ip_check_returns_503(client):

    limiter = FakeRateLimiter(RateLimiterUnavailableError("Redis unavailable."))

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jawad Sabbah",
            "email": "jawad@example.com",
            "password": "DocketStrongPassword2026!",
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Rate limiting service is temporarily unavailable."
    )


# TEST 6: Redis unavailable during email check
def test_redis_unavailable_during_email_check_returns_503(client):

    limiter = FakeRateLimiter(
        # IP check passes
        RateLimitDecision(
            allowed=True,
            limit=10,
            remaining=9,
            retry_after=0,
        ),
        # Email check fails because Redis is unavailable
        RateLimiterUnavailableError("Redis unavailable."),
    )

    app.dependency_overrides[get_rate_limiter] = lambda: limiter

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Rate limiting service is temporarily unavailable."
    )

    assert len(limiter.calls) == 2
