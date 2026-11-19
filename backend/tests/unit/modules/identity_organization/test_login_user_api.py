from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    LoginUserOutput,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidEmailAddressError,
)
from app.modules.identity_organization.presentation.api.auth_router import (
    login_rate_limit,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_login_user,
)

GENERIC_INVALID_CREDENTIALS = "Invalid email or password."


# Fake Login Use Case
class FakeLoginUser:
    def __init__(self, should_fail=None):

        self.should_fail = should_fail
        self.received_data = None

    def execute(self, data):

        self.received_data = data

        if self.should_fail is not None:
            raise self.should_fail

        return LoginUserOutput(
            access_token="generated-access-jwt",
            refresh_token="raw-refresh-token",
            expires_in=900,
            user_id=uuid4(),
            full_name="Jawad Sabbah",
            email="jawad@example.com",
        )


# Test Client Fixture
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    # Bypass real Redis rate limiting in these API tests
    app.dependency_overrides[login_rate_limit] = lambda: None

    # Avoid constructing real dependencies
    app.dependency_overrides[get_login_user] = lambda: FakeLoginUser()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Login Use Case
def override_login_use_case(fake_use_case):

    app.dependency_overrides[get_login_user] = lambda: fake_use_case


# TEST 1: Successful login
def test_login_user_success(client):

    fake_use_case = FakeLoginUser()

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["access_token"] == "generated-access-jwt"
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 900

    assert body["user"]["full_name"] == "Jawad Sabbah"
    assert body["user"]["email"] == "jawad@example.com"

    assert fake_use_case.received_data.email == ("jawad@example.com")

    assert fake_use_case.received_data.password == ("MyPassword123!")


# TEST 2: Refresh token is set as HTTP-only cookie
def test_login_sets_refresh_token_cookie(client):

    fake_use_case = FakeLoginUser()

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 200

    cookie = response.headers["set-cookie"]

    assert "docket_refresh_token=raw-refresh-token" in cookie
    assert "httponly" in cookie.lower()
    assert "path=/api/v1/auth" in cookie.lower()
    assert "samesite=lax" in cookie.lower()
    assert "max-age=2592000" in cookie.lower()

    # Refresh token must not appear in JSON response
    assert "refresh_token" not in response.json()


# TEST 3: Invalid credentials
def test_login_invalid_credentials(client):

    fake_use_case = FakeLoginUser(
        should_fail=InvalidCredentialsError(GENERIC_INVALID_CREDENTIALS)
    )

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == ("INVALID_CREDENTIALS")

    assert response.json()["error"]["message"] == (GENERIC_INVALID_CREDENTIALS)


# TEST 4: Inactive user
def test_login_inactive_user(client):

    fake_use_case = FakeLoginUser(
        should_fail=InactiveUserError(
            "Your account is inactive. Please contact support."
        )
    )

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("INACTIVE_USER")


# TEST 5: Email not verified
def test_login_email_not_verified(client):

    fake_use_case = FakeLoginUser(
        should_fail=EmailNotVerifiedError(
            "Please verify your email address before signing in."
        )
    )

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("EMAIL_NOT_VERIFIED")


# TEST 6: Invalid email format
def test_login_invalid_email(client):

    fake_use_case = FakeLoginUser(
        should_fail=InvalidEmailAddressError("Invalid email address.")
    )

    override_login_use_case(fake_use_case)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "invalid-email",
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == ("INVALID_EMAIL")


# TEST 7: Missing email
def test_login_missing_email(client):

    response = client.post(
        "/api/v1/auth/login",
        json={
            "password": "MyPassword123!",
        },
    )

    assert response.status_code == 422


# TEST 8: Missing password
def test_login_missing_password(client):

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
        },
    )

    assert response.status_code == 422


# TEST 9: Empty password
def test_login_empty_password(client):

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "",
        },
    )

    assert response.status_code == 422


# TEST 10: Extra fields rejected
def test_login_extra_fields(client):

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "jawad@example.com",
            "password": "MyPassword123!",
            "user_id": str(uuid4()),
        },
    )

    assert response.status_code == 422
