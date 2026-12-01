from app.modules.identity_organization.domain.services.role_permission_mapping import (
    get_permissions_for_role,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


def role_has_permission(
    role: MembershipRole,
    permission: Permission,
) -> bool:

    # Default deny for unknown roles or permissions.
    if not isinstance(role, MembershipRole):
        return False

    if not isinstance(permission, Permission):
        return False

    # Retrieve the permissions assigned to the role.
    role_permissions = get_permissions_for_role(role)

    # Allow only explicitly granted permissions.
    return permission in role_permissions
