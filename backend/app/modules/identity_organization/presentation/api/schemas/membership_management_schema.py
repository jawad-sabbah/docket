from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class UpdateMemberRoleRequest(BaseModel):
    """
    Request to update an organization's member role.

    OWNER cannot be assigned through the generic role-update
    endpoint. Ownership changes must follow the approved
    ownership workflow.
    """

    model_config = ConfigDict(extra="forbid")

    new_role: MembershipRole

    @field_validator("new_role")
    @classmethod
    def prevent_owner_assignment(cls, value):

        if value == MembershipRole.OWNER:
            raise ValueError(
                "The OWNER role cannot be assigned through "
                "the member role update endpoint."
            )

        return value


class UpdateMemberRoleResponse(BaseModel):
    """
    Represents a successful organization member role update.

    Includes the information required for future audit integration.
    """

    model_config = ConfigDict(extra="forbid")

    acting_user_id: UUID
    organization_id: UUID
    membership_id: UUID

    previous_role: MembershipRole
    new_role: MembershipRole

    modified_at: datetime


class RemoveOrganizationMemberResponse(BaseModel):
    """
    Represents a successful organization membership removal.

    The user account remains intact. Only the organization
    membership is deactivated.
    """

    model_config = ConfigDict(extra="forbid")

    acting_user_id: UUID
    organization_id: UUID
    membership_id: UUID

    previous_role: MembershipRole

    previous_status: Literal["active"]
    new_status: Literal["inactive"]

    removed_at: datetime
