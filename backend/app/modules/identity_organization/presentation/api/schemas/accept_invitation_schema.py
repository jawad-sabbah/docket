from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class AcceptInvitationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=1,
        max_length=512,
        repr=False,
    )


class AcceptInvitationResponse(BaseModel):
    membership_id: UUID

    organization_id: UUID

    role: MembershipRole

    status: str

    accepted_at: datetime
