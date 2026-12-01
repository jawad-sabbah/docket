from types import MappingProxyType
from typing import Mapping

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)

# Centralized mapping between organization roles and permissions.
# Each role receives only the permissions explicitly assigned to it.

ROLE_PERMISSIONS: Mapping[
    MembershipRole,
    frozenset[Permission],
] = MappingProxyType(
    {
        # Organization Owner: Full organization access.
        MembershipRole.OWNER: frozenset(Permission),
        # Organization Administrator: All permissions except
        # employee invitations and role assignments.
        MembershipRole.ADMINISTRATOR: (
            frozenset(Permission)
            - {
                Permission.INVITE_MEMBERS,
                Permission.ASSIGN_ROLES,
            }
        ),
        # Editor: Can manage documents and invoices but cannot
        # manage the workspace, invite employees, or assign roles.
        MembershipRole.EDITOR: (
            frozenset(Permission)
            - {
                Permission.INVITE_MEMBERS,
                Permission.ASSIGN_ROLES,
                Permission.MANAGE_WORKSPACE,
            }
        ),
        # Contributor: Can upload, search, view documents,
        # and use the AI assistant.
        MembershipRole.CONTRIBUTOR: frozenset(
            {
                Permission.UPLOAD_DOCUMENT,
                Permission.VIEW_DOCUMENT,
                Permission.SEARCH_DOCUMENTS,
                Permission.USE_AI_ASSISTANT,
            }
        ),
        # Viewer: Read-only document access, search,
        # and AI assistant access.
        MembershipRole.VIEWER: frozenset(
            {
                Permission.VIEW_DOCUMENT,
                Permission.SEARCH_DOCUMENTS,
                Permission.USE_AI_ASSISTANT,
            }
        ),
    }
)


def get_permissions_for_role(
    role: MembershipRole,
) -> frozenset[Permission]:

    # Default deny: unknown roles receive no permissions.
    return ROLE_PERMISSIONS.get(role, frozenset())
