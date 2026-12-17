from app.modules.identity_organization.application.exceptions import (
    ResourcePermissionDeniedError,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.services.resource_authorization_policy import (
    required_resource_permission,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


class ResourceAuthorizationService:
    """
    Application service responsible for resource-level authorization.
    """

    def __init__(
        self,
        check_permission: CheckPermission,
    ):
        self._check_permission = check_permission

    def authorize_creation(
        self,
        *,
        context: OrganizationContext,
        resource_type: ResourceType,
    ) -> None:

        self._require_permission(
            context=context,
            resource_type=resource_type,
            action=ResourceAction.CREATE,
        )

    def _require_permission(
        self,
        *,
        context: OrganizationContext,
        resource_type: ResourceType,
        action: ResourceAction,
    ) -> None:

        permission = required_resource_permission(
            resource_type=resource_type,
            action=action,
        )

        if permission is None:
            raise ResourcePermissionDeniedError("Insufficient permissions.")

        allowed = self._check_permission.execute(
            context=context,
            permission=permission,
        )

        if not allowed:
            raise ResourcePermissionDeniedError("Insufficient permissions.")
