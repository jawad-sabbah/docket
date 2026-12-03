from datetime import datetime
from typing import Protocol

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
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

    def send_invitation_email(
        self,
        recipient: EmailAddress,
        invitation_url: str,
        organization_name: str,
        assigned_role: MembershipRole,
        expires_at: datetime,
    ) -> None: ...
