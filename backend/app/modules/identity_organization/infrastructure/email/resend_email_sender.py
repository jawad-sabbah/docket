import html
from datetime import datetime, timezone

import resend
from resend.exceptions import ResendError

from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class ResendEmailSender(EmailSender):
    def __init__(
        self,
        api_key: str,
        from_email: str,
    ):
        if not api_key:
            raise ValueError("Resend API key is required.")

        if not from_email:
            raise ValueError("Sender email address is required.")

        self._api_key = api_key
        self._from_email = from_email

    def send_verification_email(
        self,
        recipient: EmailAddress,
        verification_url: str,
    ) -> None:

        resend.api_key = self._api_key

        safe_url = html.escape(verification_url, quote=True)

        html_content = f"""
        <!DOCTYPE html>
        <html>
            <body>
                <h2>Welcome to Docket!</h2>

                <p>Thank you for creating your Docket account.</p>

                <p>Please verify your email address by clicking below:</p>

                <p>
                    <a href="{safe_url}">
                        Verify my email address
                    </a>
                </p>

                <p>This verification link expires in 24 hours.</p>

                <p>
                    If you did not create a Docket account,
                    you can ignore this email.
                </p>
            </body>
        </html>
        """

        text_content = (
            "Welcome to Docket!\n\n"
            "Please verify your email address using this link:\n"
            f"{verification_url}\n\n"
            "This verification link expires in 24 hours.\n\n"
            "If you did not create a Docket account, "
            "you can ignore this email."
        )

        params = {
            "from": self._from_email,
            "to": [recipient.value],
            "subject": "Verify your Docket email address",
            "html": html_content,
            "text": text_content,
        }

        try:
            resend.Emails.send(params)

        except ResendError as exc:
            raise EmailDeliveryError("Failed to send verification email.") from exc

    def send_password_reset_email(
        self,
        recipient: EmailAddress,
        reset_url: str,
    ) -> None:

        resend.api_key = self._api_key

        # 1. Escape URL for HTML
        safe_reset_url = html.escape(reset_url, quote=True)

        # 2. Create HTML email
        html_body = f"""
        <!DOCTYPE html>
        <html>
            <body>
                <h2>Reset your Docket password</h2>

                <p>
                    We received a request to reset your Docket password.
                </p>

                <p>
                    Click the button below to create a new password:
                </p>

                <p>
                    <a href="{safe_reset_url}">
                        Reset Password
                    </a>
                </p>

                <p>
                    This link expires in 1 hour.
                </p>

                <p>
                    If you did not request a password reset,
                    you can safely ignore this email.
                </p>

                <p>
                    The Docket Team
                </p>
            </body>
        </html>
        """

        # 3. Create plain text email
        text_body = f"""
        Reset your Docket password

        We received a request to reset your Docket password.

        Open this link to create a new password:

        {reset_url}

        This link expires in 1 hour.

        If you did not request a password reset,
        you can safely ignore this email.

        The Docket Team
        """

        # 4. Prepare Resend parameters
        params: resend.Emails.SendParams = {
            "from": self._from_email,
            "to": [recipient.value],
            "subject": "Reset your Docket password",
            "html": html_body,
            "text": text_body,
        }

        # 5. Send email
        try:
            resend.Emails.send(params)

        except resend.exceptions.ResendError as exc:
            raise EmailDeliveryError("Failed to send password reset email.") from exc

    def send_invitation_email(
        self,
        recipient: EmailAddress,
        invitation_url: str,
        organization_name: str,
        assigned_role: MembershipRole,
        expires_at: datetime,
    ) -> None:

        if expires_at.tzinfo is None or expires_at.utcoffset() is None:
            raise ValueError("Invitation expiration must be timezone-aware.")

        resend.api_key = self._api_key

        # 1. Format invitation information.
        role_label = assigned_role.value.replace("_", " ").title()

        expiration_display = expires_at.astimezone(timezone.utc).strftime(
            "%B %d, %Y at %H:%M UTC"
        )

        # 2. Escape dynamic values before inserting into HTML.
        safe_url = html.escape(invitation_url, quote=True)

        safe_organization_name = html.escape(
            organization_name,
            quote=True,
        )

        safe_role = html.escape(
            role_label,
            quote=True,
        )

        safe_expiration = html.escape(
            expiration_display,
            quote=True,
        )

        # 3. Create HTML invitation email.
        html_content = f"""
        <!DOCTYPE html>
        <html>
            <body>
                <h2>You're invited to Docket!</h2>

                <p>
                    You have been invited to join
                    <strong>{safe_organization_name}</strong>
                    on Docket.
                </p>

                <p>
                    Your assigned organization role is:
                    <strong>{safe_role}</strong>
                </p>

                <p>
                    Click below to accept your invitation:
                </p>

                <p>
                    <a href="{safe_url}">
                        Accept Invitation
                    </a>
                </p>

                <p>
                    This invitation expires on
                    <strong>{safe_expiration}</strong>.
                </p>

                <p>
                    If you were not expecting this invitation,
                    you can safely ignore this email.
                </p>

                <p>The Docket Team</p>
            </body>
        </html>
        """

        # 4. Create plain-text invitation email.
        text_content = (
            "You're invited to Docket!\n\n"
            f"You have been invited to join {organization_name} "
            "on Docket.\n\n"
            f"Your assigned role is: {role_label}\n\n"
            "Accept your invitation using this link:\n"
            f"{invitation_url}\n\n"
            f"This invitation expires on {expiration_display}.\n\n"
            "If you were not expecting this invitation, "
            "you can safely ignore this email.\n\n"
            "The Docket Team"
        )

        # 5. Prepare Resend parameters.
        params: resend.Emails.SendParams = {
            "from": self._from_email,
            "to": [recipient.value],
            "subject": (f"You're invited to join {organization_name} on Docket"),
            "html": html_content,
            "text": text_content,
        }

        # 6. Send invitation email.
        try:
            resend.Emails.send(params)

        except ResendError as exc:
            raise EmailDeliveryError("Failed to send invitation email.") from exc
