from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class InvitationRepository(Protocol):
    def add(
        self,
        invitation: Invitation,
    ) -> None: ...

    def get_by_id(
        self,
        invitation_id: UUID,
    ) -> Invitation | None: ...

    def get_by_id_for_update(
        self,
        invitation_id: UUID,
    ) -> Invitation | None:
        """
        Retrieve and lock an invitation for modification.
        """
        ...

    def get_by_token_hash(
        self,
        token_hash: str,
    ) -> Invitation | None: ...

    def get_by_token_hash_for_update(
        self,
        token_hash: str,
    ) -> Invitation | None:
        """
        Retrieve and lock an invitation using its token hash.

        Used for operations that must prevent concurrent
        consumption of the same invitation.
        """
        ...

    def get_pending_by_email_and_organization(
        self,
        invited_email: EmailAddress,
        organization_id: UUID,
        now: datetime,
    ) -> list[Invitation]: ...

    def get_by_id_for_organization_for_update(
        self,
        invitation_id: UUID,
        organization_id: UUID,
    ) -> Invitation | None: ...

    def update(
        self,
        invitation: Invitation,
    ) -> None: ...

    def get_pending_page_by_organization(
        self,
        organization_id: UUID,
        now: datetime,
        offset: int,
        limit: int,
    ) -> list[Invitation]: ...

    def count_pending_by_organization(
        self,
        organization_id: UUID,
        now: datetime,
    ) -> int: ...
