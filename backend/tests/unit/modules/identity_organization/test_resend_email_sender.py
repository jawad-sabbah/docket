from unittest.mock import patch

import pytest
import resend
from resend.exceptions import ResendError

from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.infrastructure.email.resend_email_sender import (
    ResendEmailSender,
)


@pytest.fixture
def email_sender():

    return ResendEmailSender(
        api_key="re_test_key",
        from_email="Docket <onboarding@resend.dev>",
    )


@pytest.fixture
def recipient():

    return EmailAddress("sarah@example.com")


# TEST 1: Successful email delivery
def test_send_verification_email_success(
    email_sender,
    recipient,
    monkeypatch,
):

    monkeypatch.setattr(resend, "api_key", None, raising=False)

    verification_url = "https://docket.com/verify?token=abc123"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        mock_send.return_value = {"id": "email_123"}

        email_sender.send_verification_email(
            recipient,
            verification_url,
        )

    assert resend.api_key == "re_test_key"

    mock_send.assert_called_once()

    params = mock_send.call_args.args[0]

    assert params["from"] == "Docket <onboarding@resend.dev>"
    assert params["to"] == ["sarah@example.com"]
    assert params["subject"] == "Verify your Docket email address"

    assert verification_url in params["html"]
    assert verification_url in params["text"]


# TEST 2: Verification URL is escaped in HTML
def test_verification_url_is_html_escaped(
    email_sender,
    recipient,
):

    verification_url = 'https://docket.com/verify?token=abc123&next="dashboard"'

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_verification_email(
            recipient,
            verification_url,
        )

    params = mock_send.call_args.args[0]

    assert "&amp;" in params["html"]
    assert "&quot;" in params["html"]

    assert verification_url in params["text"]


# TEST 3: Resend API error
def test_resend_error_is_translated(
    email_sender,
    recipient,
):

    resend_error = ResendError(
        code=500,
        error_type="application_error",
        message="Resend service unavailable",
        suggested_action="Try again later.",
    )

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send",
        side_effect=resend_error,
    ):
        with pytest.raises(EmailDeliveryError) as exc_info:
            email_sender.send_verification_email(
                recipient,
                "https://docket.com/verify?token=abc123",
            )

    assert str(exc_info.value) == "Failed to send verification email."

    assert exc_info.value.__cause__ is resend_error


# TEST 4: Missing API key
def test_missing_api_key():

    with pytest.raises(ValueError):
        ResendEmailSender(
            api_key="",
            from_email="Docket <onboarding@resend.dev>",
        )


# TEST 5: Missing sender email
def test_missing_sender_email():

    with pytest.raises(ValueError):
        ResendEmailSender(
            api_key="re_test_key",
            from_email="",
        )


# TEST 1: Successfully send password reset email
def test_send_password_reset_email_success(
    email_sender,
    recipient,
):

    reset_url = "https://docket.example.com/reset-password?token=abc123&source=email"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_password_reset_email(
            recipient=recipient,
            reset_url=reset_url,
        )

    mock_send.assert_called_once()

    params = mock_send.call_args.args[0]

    assert params["from"] == "Docket <onboarding@resend.dev>"

    assert params["to"] == [recipient.value]

    assert params["subject"] == ("Reset your Docket password")

    assert reset_url.replace("&", "&amp;") in params["html"]

    assert reset_url in params["text"]

    assert "1 hour" in params["html"]

    assert "1 hour" in params["text"]


# TEST 2: HTML reset URL is escaped
def test_send_password_reset_email_html_escaping(
    email_sender,
    recipient,
):

    reset_url = "https://docket.example.com/reset-password?token=abc123&source=email"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_password_reset_email(
            recipient=recipient,
            reset_url=reset_url,
        )

    params = mock_send.call_args.args[0]

    assert "&amp;" in params["html"]

    assert reset_url not in params["html"]

    assert reset_url in params["text"]


# TEST 3: Password reset email contains expiration information
def test_send_password_reset_email_expiration(
    email_sender,
    recipient,
):

    reset_url = "https://docket.example.com/reset-password?token=abc123"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_password_reset_email(
            recipient=recipient,
            reset_url=reset_url,
        )

    params = mock_send.call_args.args[0]

    assert "1 hour" in params["html"]

    assert "1 hour" in params["text"]


# TEST 4: Resend failure is translated into EmailDeliveryError
def test_send_password_reset_email_failure(
    email_sender,
    recipient,
):

    reset_url = "https://docket.example.com/reset-password?token=abc123"

    resend_error = ResendError(
        code=500,
        error_type="application_error",
        message="Resend service unavailable",
        suggested_action="Try again later.",
    )

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send",
        side_effect=resend_error,
    ):
        with pytest.raises(EmailDeliveryError) as exc_info:
            email_sender.send_password_reset_email(
                recipient=recipient,
                reset_url=reset_url,
            )

    assert isinstance(
        exc_info.value.__cause__,
        ResendError,
    )

    assert exc_info.value.__cause__ is resend_error


def test_password_reset_email_configures_api_key(
    email_sender,
    recipient,
    monkeypatch,
):

    monkeypatch.setattr(
        resend,
        "api_key",
        None,
        raising=False,
    )

    reset_url = "https://docket.com/reset-password?token=abc123"

    with patch.object(resend.Emails, "send") as mock_send:
        email_sender.send_password_reset_email(
            recipient=recipient,
            reset_url=reset_url,
        )

    assert resend.api_key == "re_test_key"

    mock_send.assert_called_once()
