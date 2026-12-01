from dataclasses import dataclass
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)

# This object represent a validated organization context


@dataclass(frozen=True)
class OrganizationContext:
    user_id: UUID
    organization_id: UUID
    membership_id: UUID
    role: MembershipRole
