from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.exceptions import (
    MembershipNotInactiveError,
)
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

    def reactivate(
        self,
        role: MembershipRole,
        now: datetime,
    ) -> None:
        """
        Reactivates an inactive organization membership.

        The role is updated using the role assigned
        in the accepted invitation.

        """

        if self.status != "inactive":
            raise MembershipNotInactiveError(
                "Only inactive memberships can be reactivated."
            )

        if not isinstance(role, MembershipRole):
            try:
                role = MembershipRole(role)

            except (ValueError, TypeError) as exc:
                raise ValueError("Invalid membership role.") from exc

        self.role = role
        self.status = "active"
        self.updated_at = now
