from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass
class Membership:
    id: UUID
    user_id: UUID
    organization_id: UUID
    role: MembershipRole
    status: str
    created_at: datetime
    updated_at: datetime

    def __post_init__(self):

        if not isinstance(self.role, MembershipRole):
            try:
                self.role = MembershipRole(self.role)

            except (ValueError, TypeError) as exc:
                raise ValueError("Invalid membership role.") from exc
