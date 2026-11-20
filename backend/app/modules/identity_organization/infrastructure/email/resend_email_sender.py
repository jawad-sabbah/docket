import html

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
