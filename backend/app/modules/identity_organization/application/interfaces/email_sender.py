from typing import Protocol

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class EmailSender(Protocol):
    def send_verification_email(
        self,
        recipient: EmailAddress,  # Email address receiving the verification email
        verification_url: str,  # Link the user clicks to verify their email
    ) -> None: ...

    def send_password_reset_email(
        self,
        recipient: EmailAddress,
        reset_url: str,
    ) -> None: ...
