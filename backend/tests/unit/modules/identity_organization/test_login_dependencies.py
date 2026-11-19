import pytest

from app.modules.identity_organization.application.use_cases.login_user import (
    LoginUser,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.argon2_hasher import (
    Argon2PasswordHasher,
)
from app.modules.identity_organization.infrastructure.security.jwt_access_token_service import (
    JWTAccessTokenService,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api import dependencies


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


# TEST 1: Successful Login dependency creation
def test_get_login_user(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_login_user()

    assert isinstance(use_case, LoginUser)


# TEST 2: Correct dependencies injected
def test_get_login_user_dependencies(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_login_user()

    assert isinstance(
        use_case._password_hasher,
        Argon2PasswordHasher,
    )

    assert isinstance(
        use_case._access_token_service,
        JWTAccessTokenService,
    )

    assert isinstance(
        use_case._token_service,
        OpaqueTokenService,
    )

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# TEST 3: Correct access token expiration
def test_get_login_user_access_token_expiration(monkeypatch):

    configure_jwt_settings(monkeypatch)

    use_case = dependencies.get_login_user()

    assert use_case._access_token_expires_in_seconds == 900


# TEST 4: Missing JWT secret
def test_get_login_user_missing_secret(monkeypatch):

    configure_jwt_settings(monkeypatch)

    monkeypatch.setitem(
        dependencies.settings,
        "JWT_SECRET_KEY",
        None,
    )

    with pytest.raises(RuntimeError):
        dependencies.get_login_user()


# TEST 5: Invalid expiration configuration
def test_get_login_user_invalid_expiration(monkeypatch):

    configure_jwt_settings(monkeypatch)

    monkeypatch.setitem(
        dependencies.settings,
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "invalid",
    )

    with pytest.raises(RuntimeError):
        dependencies.get_login_user()
