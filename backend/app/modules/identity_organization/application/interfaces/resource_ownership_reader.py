from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.resource.resource_ownership import (
    ResourceOwnership,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


class ResourceOwnershipReader(Protocol):
    def get_ownership(
        self,
        *,
        resource_type: ResourceType,
        resource_id: UUID,
        organization_id: UUID,
    ) -> ResourceOwnership | None:
        """
        Retrieve resource ownership within the specified organization.

        Return None if the resource does not exist or belongs
        to another organization.
        """
        ...
