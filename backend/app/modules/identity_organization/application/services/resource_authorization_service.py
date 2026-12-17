from uuid import UUID

from app.modules.identity_organization.application.exceptions import (
    ResourceNotFoundError,
    ResourcePermissionDeniedError,
)
from app.modules.identity_organization.application.interfaces.resource_ownership_reader import (
    ResourceOwnershipReader,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.services.resource_authorization_policy import (
    required_resource_permission,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_ownership import (
    ResourceOwnership,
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

    def _validate_context(
        self,
        context: OrganizationContext,
    ) -> None:

        if not (
            isinstance(context, OrganizationContext)
            and isinstance(context.user_id, UUID)
            and isinstance(context.organization_id, UUID)
            and isinstance(context.membership_id, UUID)
            and isinstance(context.role, MembershipRole)
        ):
            raise ResourcePermissionDeniedError("Insufficient permissions.")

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

    def authorize_existing(
        self,
        *,
        context: OrganizationContext,
        resource_type: ResourceType,
        action: ResourceAction,
        resource_id: UUID,
        ownership_reader: ResourceOwnershipReader,
    ) -> ResourceOwnership:

        # Creation must use authorize_creation().
        if action is ResourceAction.CREATE:
            raise ResourcePermissionDeniedError("Insufficient permissions.")

        # Validate organization context and RBAC permissions.
        self._require_permission(
            context=context,
            resource_type=resource_type,
            action=action,
        )

        # Validate the resource identifier.
        if not isinstance(resource_id, UUID):
            raise ResourceNotFoundError("Resource not found.")

        # Retrieve ownership within the validated organization.
        ownership = ownership_reader.get_ownership(
            resource_type=resource_type,
            resource_id=resource_id,
            organization_id=context.organization_id,
        )

        # Reject missing or mismatched resource ownership.
        if not isinstance(ownership, ResourceOwnership):
            raise ResourceNotFoundError("Resource not found.")

        if not ownership.matches(
            resource_type=resource_type,
            resource_id=resource_id,
            organization_id=context.organization_id,
        ):
            raise ResourceNotFoundError("Resource not found.")

        return ownership

    def _require_permission(
        self,
        *,
        context: OrganizationContext,
        resource_type: ResourceType,
        action: ResourceAction,
    ) -> None:

        self._validate_context(context)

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
