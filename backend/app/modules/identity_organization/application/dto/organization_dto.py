from dataclasses import dataclass
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass(frozen=True)
class CreateOrganizationInput:
    name: str


@dataclass(frozen=True)
class CreateOrganizationOutput:
    id: UUID
    name: str
    slug: str
    status: str
    role: MembershipRole
