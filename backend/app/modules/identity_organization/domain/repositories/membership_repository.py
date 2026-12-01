from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)


class MembershipRepository(Protocol):
    def save(
        self,
        membership: Membership,
    ) -> None: ...

    def get_by_id(
        self,
        membership_id: UUID,
    ) -> Membership | None: ...

    # Check whether a user belongs to an organization
    def get_by_user_and_organization(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> Membership | None: ...

    # Retrieve all memberships belonging to a user
    def get_all_by_user(
        self,
        user_id: UUID,
    ) -> list[Membership]: ...
