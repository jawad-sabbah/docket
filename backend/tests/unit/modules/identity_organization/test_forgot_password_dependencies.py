import pytest

from app.modules.identity_organization.application.use_cases.forgot_password import (
    ForgotPassword,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api import dependencies

PASSWORD_RESET_URL = "http://localhost:3000/reset-password"


# Helper: Configure password reset settings
def configure_password_reset_settings(monkeypatch):

    monkeypatch.setitem(
        dependencies.settings,
        "PASSWORD_RESET_URL",
        PASSWORD_RESET_URL,
    )


# TEST 1: Successful dependency creation
def test_get_forgot_password(monkeypatch):

    configure_password_reset_settings(monkeypatch)

    fake_email_sender = object()

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: fake_email_sender,
    )

    use_case = dependencies.get_forgot_password()

    assert isinstance(use_case, ForgotPassword)


# TEST 2: Correct Unit of Work injected
def test_forgot_password_unit_of_work(monkeypatch):

    configure_password_reset_settings(monkeypatch)

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: object(),
    )

    use_case = dependencies.get_forgot_password()

    assert use_case._unit_of_work_factory is (SQLAlchemyUnitOfWork)


# TEST 3: Correct TokenService injected
def test_forgot_password_token_service(monkeypatch):

    configure_password_reset_settings(monkeypatch)

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: object(),
    )

    use_case = dependencies.get_forgot_password()

    assert isinstance(
        use_case._token_service,
        OpaqueTokenService,
    )


# TEST 4: Correct EmailSender injected
def test_forgot_password_email_sender(monkeypatch):

    configure_password_reset_settings(monkeypatch)

    fake_email_sender = object()

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: fake_email_sender,
    )

    use_case = dependencies.get_forgot_password()

    assert use_case._email_sender is fake_email_sender


# TEST 5: Correct password reset URL injected
def test_forgot_password_reset_url(monkeypatch):

    configure_password_reset_settings(monkeypatch)

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: object(),
    )

    use_case = dependencies.get_forgot_password()

    assert use_case._password_reset_url == PASSWORD_RESET_URL


# TEST 6: Missing password reset URL
def test_forgot_password_missing_reset_url(monkeypatch):

    monkeypatch.delitem(
        dependencies.settings,
        "PASSWORD_RESET_URL",
        raising=False,
    )

    with pytest.raises(
        RuntimeError,
        match="PASSWORD_RESET_URL is not configured.",
    ):
        dependencies.get_forgot_password()


# TEST 7: Empty password reset URL
def test_forgot_password_empty_reset_url(monkeypatch):

    monkeypatch.setitem(
        dependencies.settings,
        "PASSWORD_RESET_URL",
        "",
    )

    with pytest.raises(
        RuntimeError,
        match="PASSWORD_RESET_URL cannot be empty.",
    ):
        dependencies.get_forgot_password()
