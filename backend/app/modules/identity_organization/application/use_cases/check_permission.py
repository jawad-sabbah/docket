from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


class CheckPermission:
    """
    Application use case responsible for checking whether an
    organization member is allowed to perform a requested action.

    It delegates the authorization decision to the centralized
    AuthorizationService.

    It does not access the database or handle HTTP responses.
    """

    def __init__(
        self,
        authorization_service: AuthorizationService,
    ):
        self._authorization_service = authorization_service

    def execute(
        self,
        *,
        context: OrganizationContext,
        permission: Permission,
    ) -> bool:

        return self._authorization_service.has_permission(
            context=context,
            permission=permission,
        )
