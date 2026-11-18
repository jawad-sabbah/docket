import pytest

from app.core.config import settings
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.infrastructure.email.resend_email_sender import (
    ResendEmailSender,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_email_sender,
    get_register_user,
)

from app.modules.identity_organization.presentation.api.dependencies import (
    get_resend_verification_email,
)

from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
)


@pytest.fixture
def configured_settings(monkeypatch):

    monkeypatch.setitem(
        settings,
        "RESEND_API_KEY",
        "re_test_key",
    )

    monkeypatch.setitem(
        settings,
        "EMAIL_FROM",
        "Docket <onboarding@resend.dev>",
    )

    monkeypatch.setitem(
        settings,
        "EMAIL_VERIFICATION_URL",
        "http://localhost:3000/verify-email",
    )


def test_get_email_sender(configured_settings):

    sender = get_email_sender()

    assert isinstance(sender, ResendEmailSender)


def test_get_register_user(configured_settings):

    use_case = get_register_user()

    assert isinstance(use_case, RegisterUser)


def test_missing_resend_api_key(monkeypatch):

    monkeypatch.setitem(settings, "RESEND_API_KEY", "")

    with pytest.raises(RuntimeError):
        get_email_sender()


def test_missing_sender_email(monkeypatch):

    monkeypatch.setitem(settings, "EMAIL_FROM", "")

    with pytest.raises(RuntimeError):
        get_email_sender()


def test_missing_verification_url(configured_settings, monkeypatch):

    monkeypatch.setitem(
        settings,
        "EMAIL_VERIFICATION_URL",
        "",
    )

    with pytest.raises(RuntimeError):
        get_register_user()


def test_get_resend_verification_email(configured_settings):

    use_case = get_resend_verification_email()

    assert isinstance(use_case, ResendVerificationEmail)