from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass(frozen=True)
class InvitationOutput:
    """
    Safe invitation metadata returned by application use cases.

    Never includes raw invitation tokens or token hashes.
    """

    id: UUID
    invited_email: str
    organization_id: UUID
    assigned_role: MembershipRole
    status: InvitationStatus
    expires_at: datetime


@dataclass(frozen=True)
class CreateInvitationOutput(InvitationOutput):
    pass


@dataclass(frozen=True)
class ResendInvitationOutput(InvitationOutput):
    pass


@dataclass(frozen=True)
class AcceptInvitationOutput:
    membership_id: UUID
    organization_id: UUID
    role: MembershipRole
    status: str
    accepted_at: datetime
