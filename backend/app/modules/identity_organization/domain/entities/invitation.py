from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationExpirationError,
    InvalidInvitationRoleError,
    InvalidInvitationStatusError,
    InvalidInvitationTokenHashError,
    InvitationExpiredError,
    InvitationNotExpiredError,
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass
class Invitation:
    """
    Represents an invitation sent by an organization member
    to invite an email address into an organization workspace.

    The entity stores only the hashed invitation token.
    The raw token must never be persisted.
    """

    id: UUID
    organization_id: UUID
    invited_email: EmailAddress
    assigned_role: MembershipRole
    token_hash: str
    invited_by_user_id: UUID

    expires_at: datetime
    created_at: datetime

    status: InvitationStatus = InvitationStatus.PENDING

    accepted_at: datetime | None = None
    revoked_at: datetime | None = None
    expired_at: datetime | None = None

    def __post_init__(self):

        if not isinstance(self.invited_email, EmailAddress):
            raise TypeError("Invited email must be an EmailAddress object.")

        if not isinstance(self.assigned_role, MembershipRole):
            try:
                self.assigned_role = MembershipRole(self.assigned_role)
            except (ValueError, TypeError) as exc:
                raise InvalidInvitationRoleError("Invalid invitation role.") from exc

        if not isinstance(self.status, InvitationStatus):
            try:
                self.status = InvitationStatus(self.status)
            except (ValueError, TypeError) as exc:
                raise InvalidInvitationStatusError(
                    "Invalid invitation status."
                ) from exc

        if not isinstance(self.token_hash, str) or not self.token_hash.strip():
            raise InvalidInvitationTokenHashError(
                "Invitation token hash cannot be empty."
            )

        if self.expires_at <= self.created_at:
            raise InvalidInvitationExpirationError(
                "Invitation expiration must be after creation."
            )

    def is_valid_at(self, now: datetime) -> bool:
        """
        Returns True only when the invitation is pending
        and has not expired.
        """

        return self.status == InvitationStatus.PENDING and now < self.expires_at

    def accept(self, now: datetime) -> None:
        """
        Accepts a valid pending invitation.
        """

        if self.status != InvitationStatus.PENDING:
            raise InvitationNotPendingError("Only pending invitations can be accepted.")

        if now >= self.expires_at:
            raise InvitationExpiredError("Cannot accept an expired invitation.")

        self.status = InvitationStatus.ACCEPTED
        self.accepted_at = now

    def revoke(self, now: datetime) -> None:
        """
        Revokes a valid pending invitation.
        """

        if self.status != InvitationStatus.PENDING:
            raise InvitationNotPendingError("Only pending invitations can be revoked.")

        if now >= self.expires_at:
            raise InvitationExpiredError("Cannot revoke an expired invitation.")

        self.status = InvitationStatus.REVOKED
        self.revoked_at = now

    def expire(self, now: datetime) -> None:
        """
        Marks a pending invitation as expired.
        """

        if self.status != InvitationStatus.PENDING:
            raise InvitationNotPendingError("Only pending invitations can expire.")

        if now < self.expires_at:
            raise InvitationNotExpiredError(
                "Cannot expire an invitation before its expiration time."
            )

        self.status = InvitationStatus.EXPIRED
        self.expired_at = now
