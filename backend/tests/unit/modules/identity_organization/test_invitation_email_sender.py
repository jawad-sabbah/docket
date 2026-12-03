from datetime import datetime, timezone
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
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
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


@pytest.fixture
def expires_at():

    return datetime(
        2026,
        12,
        10,
        15,
        30,
        tzinfo=timezone.utc,
    )


# ============================================================
# TEST 1: SUCCESSFUL INVITATION EMAIL DELIVERY
# ============================================================


def test_send_invitation_email_success(
    email_sender,
    recipient,
    expires_at,
):

    invitation_url = "https://docket.example.com/accept-invitation?token=abc123"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        mock_send.return_value = {"id": "email_invitation_123"}

        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url=invitation_url,
            organization_name="ABC Restaurant",
            assigned_role=MembershipRole.EDITOR,
            expires_at=expires_at,
        )

    assert resend.api_key == "re_test_key"

    mock_send.assert_called_once()

    params = mock_send.call_args.args[0]

    assert params["from"] == "Docket <onboarding@resend.dev>"

    assert params["to"] == ["sarah@example.com"]

    assert params["subject"] == ("You're invited to join ABC Restaurant on Docket")

    assert invitation_url in params["html"]

    assert invitation_url in params["text"]

    assert "ABC Restaurant" in params["html"]

    assert "Editor" in params["html"]
    assert "Editor" in params["text"]


# ============================================================
# TEST 2: INVITATION URL IS HTML ESCAPED
# ============================================================


def test_invitation_url_is_html_escaped(
    email_sender,
    recipient,
    expires_at,
):

    invitation_url = 'https://docket.example.com/invite?token=abc123&next="dashboard"'

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url=invitation_url,
            organization_name="ABC Restaurant",
            assigned_role=MembershipRole.EDITOR,
            expires_at=expires_at,
        )

    params = mock_send.call_args.args[0]

    assert "&amp;" in params["html"]

    assert "&quot;" in params["html"]

    assert invitation_url in params["text"]


# ============================================================
# TEST 3: ORGANIZATION NAME IS HTML ESCAPED
# ============================================================


def test_organization_name_is_html_escaped(
    email_sender,
    recipient,
    expires_at,
):

    organization_name = "<ABC & Restaurant>"

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url="https://docket.example.com/invite?token=abc123",
            organization_name=organization_name,
            assigned_role=MembershipRole.EDITOR,
            expires_at=expires_at,
        )

    params = mock_send.call_args.args[0]

    assert "&lt;ABC &amp; Restaurant&gt;" in params["html"]


# ============================================================
# TEST 4: INVITATION EMAIL CONTAINS ASSIGNED ROLE
# ============================================================


@pytest.mark.parametrize(
    "role, expected_label",
    [
        (MembershipRole.ADMINISTRATOR, "Administrator"),
        (MembershipRole.EDITOR, "Editor"),
        (MembershipRole.CONTRIBUTOR, "Contributor"),
        (MembershipRole.VIEWER, "Viewer"),
    ],
)
def test_invitation_email_contains_assigned_role(
    email_sender,
    recipient,
    expires_at,
    role,
    expected_label,
):

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url="https://docket.example.com/invite?token=abc123",
            organization_name="ABC Restaurant",
            assigned_role=role,
            expires_at=expires_at,
        )

    params = mock_send.call_args.args[0]

    assert expected_label in params["html"]

    assert expected_label in params["text"]


# ============================================================
# TEST 5: INVITATION EMAIL CONTAINS EXPIRATION DATE
# ============================================================


def test_invitation_email_contains_expiration(
    email_sender,
    recipient,
    expires_at,
):

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url="https://docket.example.com/invite?token=abc123",
            organization_name="ABC Restaurant",
            assigned_role=MembershipRole.EDITOR,
            expires_at=expires_at,
        )

    params = mock_send.call_args.args[0]

    assert "December 10, 2026 at 15:30 UTC" in params["html"]

    assert "December 10, 2026 at 15:30 UTC" in params["text"]


# ============================================================
# TEST 6: RESEND FAILURE IS TRANSLATED
# ============================================================


def test_invitation_email_resend_failure(
    email_sender,
    recipient,
    expires_at,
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
            email_sender.send_invitation_email(
                recipient=recipient,
                invitation_url="https://docket.example.com/invite?token=abc123",
                organization_name="ABC Restaurant",
                assigned_role=MembershipRole.EDITOR,
                expires_at=expires_at,
            )

    assert str(exc_info.value) == ("Failed to send invitation email.")

    assert exc_info.value.__cause__ is resend_error


# ============================================================
# TEST 7: API KEY IS CONFIGURED BEFORE SENDING
# ============================================================


def test_invitation_email_configures_api_key(
    email_sender,
    recipient,
    expires_at,
    monkeypatch,
):

    monkeypatch.setattr(
        resend,
        "api_key",
        None,
        raising=False,
    )

    with patch.object(
        resend.Emails,
        "send",
    ) as mock_send:
        email_sender.send_invitation_email(
            recipient=recipient,
            invitation_url="https://docket.example.com/invite?token=abc123",
            organization_name="ABC Restaurant",
            assigned_role=MembershipRole.EDITOR,
            expires_at=expires_at,
        )

    assert resend.api_key == "re_test_key"

    mock_send.assert_called_once()


# ============================================================
# TEST 8: NAIVE EXPIRATION DATETIME IS REJECTED
# ============================================================


def test_invitation_email_rejects_naive_expiration(
    email_sender,
    recipient,
):

    naive_expiration = datetime.now()

    with patch(
        "app.modules.identity_organization.infrastructure.email.resend_email_sender.resend.Emails.send"
    ) as mock_send:
        with pytest.raises(
            ValueError,
            match="Invitation expiration must be timezone-aware.",
        ):
            email_sender.send_invitation_email(
                recipient=recipient,
                invitation_url="https://docket.example.com/invite?token=abc123",
                organization_name="ABC Restaurant",
                assigned_role=MembershipRole.EDITOR,
                expires_at=naive_expiration,
            )

    mock_send.assert_not_called()
