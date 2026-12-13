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
class CreateInvitationOutput:
    id: UUID
    invited_email: str
    organization_id: UUID
    assigned_role: MembershipRole
    status: InvitationStatus
    expires_at: datetime
