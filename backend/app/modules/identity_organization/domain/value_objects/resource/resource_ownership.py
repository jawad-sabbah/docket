from dataclasses import dataclass
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


@dataclass(frozen=True, kw_only=True)
class ResourceOwnership:
    resource_type: ResourceType
    resource_id: UUID
    organization_id: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.resource_type, ResourceType):
            raise ValueError("Invalid resource type.")

        if not isinstance(self.resource_id, UUID):
            raise ValueError("Invalid resource identifier.")

        if not isinstance(self.organization_id, UUID):
            raise ValueError("Invalid owning organization identifier.")

    def matches(
        self,
        *,
        resource_type: ResourceType,
        resource_id: UUID,
        organization_id: UUID,
    ) -> bool:
        return (
            self.resource_type is resource_type
            and self.resource_id == resource_id
            and self.organization_id == organization_id
        )
