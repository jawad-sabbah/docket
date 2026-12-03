from datetime import datetime
from urllib.parse import urlencode, urlsplit, urlunsplit

from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)


class SendInvitationEmail:
    """
    Sends an invitation email after the invitation has been
    successfully persisted.

    This use case does not manage database transactions.

    The caller must commit the invitation before invoking
    this use case.
    """

    def __init__(
        self,
        *,
        email_sender: EmailSender,
        token_manager: InvitationTokenManager,
        invitation_acceptance_url: str,
    ):

        parsed_url = urlsplit(invitation_acceptance_url)

        if (
            parsed_url.scheme not in {"https", "http"}
            or not parsed_url.netloc
            or parsed_url.fragment
        ):
            raise ValueError("A valid invitation acceptance URL is required.")

        self._email_sender = email_sender
        self._token_manager = token_manager
        self._invitation_acceptance_url = invitation_acceptance_url

    def execute(
        self,
        *,
        invitation: Invitation,
        raw_token: str,
        organization_name: str,
        now: datetime,
    ) -> None:

        # 1. Ensure the invitation is still pending.
        if invitation.status != InvitationStatus.PENDING:
            raise InvitationNotPendingError("Only pending invitations can be emailed.")

        # 2. Ensure the invitation has not expired.
        if now >= invitation.expires_at:
            raise InvitationExpiredError("Cannot send an expired invitation.")

        # 3. Verify that the raw token matches the stored hash.
        if not self._token_manager.verify(
            raw_token,
            invitation.token_hash,
        ):
            raise InvalidInvitationTokenError("Invalid invitation token.")

        # 4. Construct the invitation acceptance URL.
        parsed_url = urlsplit(self._invitation_acceptance_url)

        query = parsed_url.query

        token_parameter = urlencode(
            {
                "token": raw_token,
            }
        )

        query = f"{query}&{token_parameter}" if query else token_parameter

        invitation_url = urlunsplit(
            (
                parsed_url.scheme,
                parsed_url.netloc,
                parsed_url.path,
                query,
                "",
            )
        )

        # 5. Send the email.
        # EmailDeliveryError is deliberately propagated.
        self._email_sender.send_invitation_email(
            recipient=invitation.invited_email,
            invitation_url=invitation_url,
            organization_name=organization_name,
            assigned_role=invitation.assigned_role,
            expires_at=invitation.expires_at,
        )
