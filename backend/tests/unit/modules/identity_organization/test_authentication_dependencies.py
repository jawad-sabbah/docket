from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.application.use_cases.authenticate_user import (
    AuthenticateUser,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.jwt_access_token_service import (
    JWTAccessTokenService,
)
from app.modules.identity_organization.presentation.api import dependencies


# Fake AuthenticateUser Use Case
class FakeAuthenticateUser:
    def __init__(self, error=None):

        self.error = error
        self.received_data = None
        self.calls = 0

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return AuthenticateUserOutput(
            user_id=uuid4(),
            session_id=uuid4(),
            full_name="Jawad Sabbah",
            email="jawad@example.com",
        )


# Helper: Configure JWT Settings
def configure_jwt_settings(monkeypatch):

    values = {
        "JWT_SECRET_KEY": ("test-secret-key-that-is-at-least-32-bytes"),
        "JWT_ALGORITHM": "HS256",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "15",
        "JWT_ISSUER": "docket",
        "JWT_AUDIENCE": "docket-api",
    }

    for key, value in values.items():
        monkeypatch.setitem(
            dependencies.settings,
            key,
            value,
        )


# Helper: Create Bearer Credentials
def create_credentials(
    token="valid-access-jwt",
    scheme="Bearer",
):

    return HTTPAuthorizationCredentials(
        scheme=scheme,
        credentials=token,
    )


# TEST 1: Successful authentication dependency creation
def test_get_authenticate_user(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_authenticate_user()

    assert isinstance(use_case, AuthenticateUser)


# TEST 2: Correct JWT service injected
def test_get_authenticate_user_jwt_service(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_authenticate_user()

    assert isinstance(
        use_case._access_token_service,
        JWTAccessTokenService,
    )


# TEST 3: Correct Unit of Work injected
def test_get_authenticate_user_unit_of_work(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_authenticate_user()

    assert use_case._unit_of_work_factory is (SQLAlchemyUnitOfWork)


# TEST 4: Missing JWT configuration
def test_get_authenticate_user_missing_secret(monkeypatch):

    configure_jwt_settings(monkeypatch)

    monkeypatch.setitem(
        dependencies.settings,
        "JWT_SECRET_KEY",
        None,
    )

    with pytest.raises(RuntimeError):
        dependencies.get_authenticate_user()


# TEST 5: Invalid expiration configuration
def test_get_authenticate_user_invalid_expiration(monkeypatch):

    configure_jwt_settings(monkeypatch)

    monkeypatch.setitem(
        dependencies.settings,
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "invalid",
    )

    with pytest.raises(RuntimeError):
        dependencies.get_authenticate_user()


# TEST 6: Successful get_current_user
def test_get_current_user_success():

    fake_use_case = FakeAuthenticateUser()

    credentials = create_credentials()

    result = dependencies.get_current_user(
        credentials=credentials,
        use_case=fake_use_case,
    )

    assert isinstance(result, AuthenticateUserOutput)

    assert result.full_name == "Jawad Sabbah"

    assert result.email == "jawad@example.com"

    assert fake_use_case.calls == 1

    assert fake_use_case.received_data.access_token == ("valid-access-jwt")


# TEST 7: Missing Bearer credentials
def test_get_current_user_missing_credentials():

    fake_use_case = FakeAuthenticateUser()

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_current_user(
            credentials=None,
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 401

    assert exc_info.value.headers["WWW-Authenticate"] == "Bearer"

    assert fake_use_case.calls == 0


# TEST 8: Invalid authentication scheme
def test_get_current_user_invalid_scheme():

    fake_use_case = FakeAuthenticateUser()

    credentials = create_credentials(
        scheme="Basic",
    )

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_current_user(
            credentials=credentials,
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 401

    assert fake_use_case.calls == 0


# TEST 9: Invalid access token
def test_get_current_user_invalid_token():

    fake_use_case = FakeAuthenticateUser(
        error=InvalidAccessTokenError("Access token is invalid or expired.")
    )

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_current_user(
            credentials=create_credentials("invalid-token"),
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 401

    assert exc_info.value.headers["WWW-Authenticate"] == "Bearer"

    assert fake_use_case.calls == 1


# TEST 10: Inactive user
def test_get_current_user_inactive_user():

    fake_use_case = FakeAuthenticateUser(
        error=InactiveUserError("Your account is inactive.")
    )

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_current_user(
            credentials=create_credentials(),
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 403

    assert exc_info.value.detail == "Your account is inactive."


# TEST 11: Email not verified
def test_get_current_user_email_not_verified():

    fake_use_case = FakeAuthenticateUser(
        error=EmailNotVerifiedError("Please verify your email address.")
    )

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_current_user(
            credentials=create_credentials(),
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 403

    assert exc_info.value.detail == ("Please verify your email address.")
