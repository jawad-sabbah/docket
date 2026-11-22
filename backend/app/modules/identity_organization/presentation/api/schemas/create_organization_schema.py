from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class CreateOrganizationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=1,
        max_length=150,
    )

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


class CreateOrganizationResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    status: str
    role: MembershipRole
