from collections.abc import Callable

from fastapi import Depends, HTTPException, status

from app.modules.identity_organization.application.services.resource_authorization_service import (
    ResourceAuthorizationService,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_organization_context,
)


def get_authorization_service() -> AuthorizationService:
    """
    Provide the centralized authorization service.
    """
    return AuthorizationService()


def get_check_permission(
    authorization_service: AuthorizationService = Depends(get_authorization_service),
) -> CheckPermission:
    """
    Provide the application use case responsible for permission checks.
    """
    return CheckPermission(
        authorization_service=authorization_service,
    )


def get_resource_authorization_service(
    check_permission: CheckPermission = Depends(get_check_permission),
) -> ResourceAuthorizationService:

    return ResourceAuthorizationService(
        check_permission=check_permission,
    )


def require_permission(
    permission: Permission,
) -> Callable[..., None]:
    """
    Create a reusable FastAPI dependency that requires a specific
    permission before allowing access to an endpoint.

    The dependency obtains a validated OrganizationContext from DOC-22
    and delegates the authorization decision to the CheckPermission
    use case.

    Requests without the required permission are rejected with HTTP 403.
    """

    def permission_dependency(
        context: OrganizationContext = Depends(get_organization_context),
        use_case: CheckPermission = Depends(get_check_permission),
    ) -> None:

        allowed = use_case.execute(
            context=context,
            permission=permission,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )

    return permission_dependency
