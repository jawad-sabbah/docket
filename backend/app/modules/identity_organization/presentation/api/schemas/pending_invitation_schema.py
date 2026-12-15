from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class InvitationInviterResponse(BaseModel):
    """
    Represents the organization member who sent the invitation.
    """

    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    full_name: str | None
    email: str


class PendingInvitationResponse(BaseModel):
    """
    Represents a pending organization invitation.

    Sensitive token information is never exposed.
    """

    model_config = ConfigDict(extra="forbid")

    invitation_id: UUID
    invited_email: str

    assigned_role: MembershipRole
    status: InvitationStatus

    invited_by: InvitationInviterResponse | None

    created_at: datetime
    expires_at: datetime
