from app.modules.identity_organization.domain.services.authorization_policy import (
    role_has_permission,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


class AuthorizationService:
    """
    Centralized service responsible for evaluating whether an
    authenticated organization member has permission to perform
    a requested action.

    The service uses the validated OrganizationContext from DOC-22
    and the role-permission rules defined in DOC-23.

    No database access or HTTP handling is performed here.
    """

    def has_permission(
        self,
        *,
        context: OrganizationContext,
        permission: Permission,
    ) -> bool:

        # Reject missing or invalid organization contexts.
        if not isinstance(context, OrganizationContext):
            return False

        # Evaluate the requested permission against the user's role.
        return role_has_permission(
            context.role,
            permission,
        )
