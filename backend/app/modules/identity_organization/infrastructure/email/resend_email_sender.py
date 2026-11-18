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
