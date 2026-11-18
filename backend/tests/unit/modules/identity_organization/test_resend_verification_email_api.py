import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    ResendVerificationEmailOutput,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidEmailAddressError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_resend_verification_email,
)

GENERIC_MESSAGE = "If an eligible account exists, a verification email will be sent."


# Fake Resend Verification Use Case
class FakeResendVerificationEmail:
    def __init__(self, should_fail=False):

        self.should_fail = should_fail
        self.received_data = None

    def execute(self, data):

        self.received_data = data

        if self.should_fail:
            raise InvalidEmailAddressError("Invalid email address format.")

        return ResendVerificationEmailOutput(message=GENERIC_MESSAGE)


# Test Client Fixture
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# TEST 1: Successful resend request
def test_resend_verification_email_success(client):

    fake_use_case = FakeResendVerificationEmail()

    app.dependency_overrides[get_resend_verification_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "sarah@example.com",
        },
    )

    assert response.status_code == 200

    assert response.json() == {"message": GENERIC_MESSAGE}

    assert fake_use_case.received_data.email == ("sarah@example.com")


# TEST 2: Email is normalized by request schema
def test_resend_verification_email_whitespace(client):

    fake_use_case = FakeResendVerificationEmail()

    app.dependency_overrides[get_resend_verification_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "  sarah@example.com  ",
        },
    )

    assert response.status_code == 200

    assert fake_use_case.received_data.email == ("sarah@example.com")


# TEST 3: Invalid email
def test_resend_verification_email_invalid_email(client):

    fake_use_case = FakeResendVerificationEmail(should_fail=True)

    app.dependency_overrides[get_resend_verification_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "invalid-email",
        },
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == ("INVALID_EMAIL")


# TEST 4: Missing email
def test_resend_verification_email_missing_email(client):

    fake_use_case = FakeResendVerificationEmail()

    app.dependency_overrides[get_resend_verification_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={},
    )

    assert response.status_code == 422


# TEST 5: Empty email
def test_resend_verification_email_empty_email(client):

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "",
        },
    )

    assert response.status_code == 422


# TEST 6: Extra fields rejected
def test_resend_verification_email_extra_fields(client):

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "sarah@example.com",
            "user_id": "123",
        },
    )

    assert response.status_code == 422


# TEST 7: Response does not reveal account existence
def test_resend_verification_response_is_generic(client):

    fake_use_case = FakeResendVerificationEmail()

    app.dependency_overrides[get_resend_verification_email] = lambda: fake_use_case

    response = client.post(
        "/api/v1/auth/email-verification/resend",
        json={
            "email": "unknown@example.com",
        },
    )

    assert response.status_code == 200

    assert response.json() == {"message": GENERIC_MESSAGE}

    assert "email_exists" not in response.json()
    assert "verification_email_sent" not in response.json()
