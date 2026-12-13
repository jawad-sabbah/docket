from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.organization import (
    Organization,
)


class OrganizationRepository(Protocol):
    def save(
        self,
        organization: Organization,
    ) -> None: ...

    def get_by_id(
        self,
        organization_id: UUID,
    ) -> Organization | None: ...

    def get_by_slug(
        self,
        slug: str,
    ) -> Organization | None: ...

    def get_by_id_for_update(
        self,
        organization_id: UUID,
    ) -> Organization | None: ...
