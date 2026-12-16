from collections.abc import Sequence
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

    def update(
        self,
        membership: Membership,
    ) -> None: ...

    def get_by_id_for_organization(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> Membership | None: ...

    def get_by_user_and_organization(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> Membership | None: ...

    def get_all_by_user(
        self,
        user_id: UUID,
    ) -> list[Membership]: ...

    def get_all_by_organization(
        self,
        organization_id: UUID,
    ) -> list[Membership]: ...

    def get_page_by_organization(
        self,
        organization_id: UUID,
        offset: int,
        limit: int,
    ) -> list[Membership]: ...

    def count_by_organization(
        self,
        organization_id: UUID,
    ) -> int: ...

    def get_by_ids_for_organization(
        self,
        membership_ids: Sequence[UUID],
        organization_id: UUID,
    ) -> list[Membership]: ...

    def update_for_organization(
        self,
        membership: Membership,
        organization_id: UUID,
    ) -> None: ...

    def get_by_id_for_update(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> Membership | None: ...

    def count_active_owners_by_organization(
        self,
        organization_id: UUID,
    ) -> int: ...
