import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.presentation.api.auth_router import (
    REFRESH_TOKEN_COOKIE_NAME,
    REFRESH_TOKEN_COOKIE_PATH,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_logout_user,
)


# Fake Logout Use Case
class FakeLogoutUser:
    def __init__(self):

        self.received_data = None
        self.calls = 0

    def execute(self, data):

        self.calls += 1
        self.received_data = data


# Test Client Fixture
@pytest.fixture
def client():

    app.dependency_overrides.clear()

    fake_use_case = FakeLogoutUser()

    app.dependency_overrides[get_logout_user] = lambda: fake_use_case

    with TestClient(app) as test_client:
        yield test_client, fake_use_case

    app.dependency_overrides.clear()


# TEST 1: Successful logout
def test_logout_user_success(client):

    test_client, fake_use_case = client

    response = test_client.post(
        "/api/v1/auth/logout",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "raw-refresh-token",
        },
    )

    assert response.status_code == 204

    assert response.content == b""

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.refresh_token == ("raw-refresh-token")

    cookie = response.headers["set-cookie"].lower()

    assert f"{REFRESH_TOKEN_COOKIE_NAME}=" in cookie
    assert "max-age=0" in cookie
    assert "httponly" in cookie
    assert f"path={REFRESH_TOKEN_COOKIE_PATH.lower()}" in cookie


# TEST 2: Missing refresh cookie
def test_logout_user_without_cookie(client):

    test_client, fake_use_case = client

    response = test_client.post(
        "/api/v1/auth/logout",
    )

    assert response.status_code == 204

    assert response.content == b""

    assert fake_use_case.calls == 0

    assert "max-age=0" in (response.headers["set-cookie"].lower())


# TEST 3: Unknown refresh token
def test_logout_user_unknown_token(client):

    test_client, fake_use_case = client

    response = test_client.post(
        "/api/v1/auth/logout",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "unknown-token",
        },
    )

    assert response.status_code == 204

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.refresh_token == ("unknown-token")

    assert "max-age=0" in (response.headers["set-cookie"].lower())


# TEST 4: Logout response contains no authentication data
def test_logout_response_contains_no_tokens(client):

    test_client, _ = client

    response = test_client.post(
        "/api/v1/auth/logout",
        cookies={
            REFRESH_TOKEN_COOKIE_NAME: "raw-refresh-token",
        },
    )

    assert response.status_code == 204

    assert response.content == b""

    assert "access_token" not in response.text

    assert "refresh_token" not in response.text
