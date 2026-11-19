from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_authenticate_user,
)


# Fake Authenticate User Use Case
class FakeAuthenticateUser:
    def __init__(self, error=None):

        self.error = error
        self.received_data = None
        self.calls = 0

        self.user_id = uuid4()
        self.session_id = uuid4()

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return AuthenticateUserOutput(
            user_id=self.user_id,
            session_id=self.session_id,
            full_name="Jawad Sabbah",
            email="jawad@example.com",
        )


# Test Client Fixture
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Authentication Use Case
def override_authenticate_user(fake_use_case):

    app.dependency_overrides[get_authenticate_user] = lambda: fake_use_case


# TEST 1: Successful authentication
def test_get_current_user_success(client):

    fake_use_case = FakeAuthenticateUser()

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer valid-access-jwt",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "id": str(fake_use_case.user_id),
        "full_name": "Jawad Sabbah",
        "email": "jawad@example.com",
    }

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.access_token == ("valid-access-jwt")


# TEST 2: Missing Authorization header
def test_get_current_user_missing_token(client):

    fake_use_case = FakeAuthenticateUser()

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
    )

    assert response.status_code == 401

    assert response.json()["detail"] == ("Authentication required.")

    assert response.headers["www-authenticate"] == "Bearer"

    assert fake_use_case.calls == 0


# TEST 3: Invalid authentication scheme
def test_get_current_user_invalid_scheme(client):

    fake_use_case = FakeAuthenticateUser()

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Basic dGVzdA==",
        },
    )

    assert response.status_code == 401

    assert fake_use_case.calls == 0


# TEST 4: Invalid access token
def test_get_current_user_invalid_token(client):

    fake_use_case = FakeAuthenticateUser(
        error=InvalidAccessTokenError("Access token is invalid or expired.")
    )

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid-jwt",
        },
    )

    assert response.status_code == 401

    assert response.json()["detail"] == ("Could not validate credentials.")

    assert response.headers["www-authenticate"] == "Bearer"


# TEST 5: Inactive user
def test_get_current_user_inactive(client):

    fake_use_case = FakeAuthenticateUser(
        error=InactiveUserError("Your account is inactive.")
    )

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer valid-access-jwt",
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Your account is inactive.")


# TEST 6: Email not verified
def test_get_current_user_email_not_verified(client):

    fake_use_case = FakeAuthenticateUser(
        error=EmailNotVerifiedError("Please verify your email address.")
    )

    override_authenticate_user(fake_use_case)

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer valid-access-jwt",
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Please verify your email address.")
