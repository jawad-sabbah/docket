from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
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


class CreateInvitationRequest(BaseModel):
    model_config = ConfigDict(  # cant submit extra fields
        extra="forbid",
    )

    invited_email: str = Field(
        min_length=1,
        max_length=255,
    )

    assigned_role: MembershipRole

    @field_validator("invited_email", mode="before")
    @classmethod
    def normalize_invited_email(cls, value):

        return EmailAddress(value).value


class InvitationResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    id: UUID

    invited_email: str

    organization_id: UUID

    assigned_role: MembershipRole

    status: InvitationStatus

    expires_at: datetime
