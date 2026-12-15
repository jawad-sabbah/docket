from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class OrganizationMemberResponse(BaseModel):
    """
    Represents a member of an organization.

    Exposes only the information required for
    organization member management.
    """

    model_config = ConfigDict(extra="forbid")

    membership_id: UUID
    user_id: UUID
    full_name: str | None
    email: str

    role: MembershipRole
    status: str

    joined_at: datetime  # source is created_at
