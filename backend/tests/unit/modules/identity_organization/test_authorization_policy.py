import pytest

from app.modules.identity_organization.domain.services.authorization_policy import (
    role_has_permission,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)

# Expected permissions based on the approved Docket role matrix.

EXPECTED_PERMISSIONS = {
    MembershipRole.OWNER: frozenset(Permission),
    MembershipRole.ADMINISTRATOR: frozenset(Permission)
    - {
        Permission.INVITE_MEMBERS,
        Permission.ASSIGN_ROLES,
    },
    MembershipRole.EDITOR: frozenset(Permission)
    - {
        Permission.INVITE_MEMBERS,
        Permission.ASSIGN_ROLES,
        Permission.MANAGE_WORKSPACE,
    },
    MembershipRole.CONTRIBUTOR: frozenset(
        {
            Permission.UPLOAD_DOCUMENT,
            Permission.VIEW_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.USE_AI_ASSISTANT,
        }
    ),
    MembershipRole.VIEWER: frozenset(
        {
            Permission.VIEW_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.USE_AI_ASSISTANT,
        }
    ),
}


# TEST 1: Check every permission against every role.


@pytest.mark.parametrize(
    "role, permission, expected",
    [
        (
            role,
            permission,
            permission in expected_permissions,
        )
        for role, expected_permissions in EXPECTED_PERMISSIONS.items()
        for permission in Permission
    ],
)
def test_role_has_permission(role, permission, expected):

    result = role_has_permission(role, permission)

    assert result is expected


# TEST 2: Unknown role must be denied.


def test_unknown_role_is_denied():

    result = role_has_permission(
        "unknown",
        Permission.VERIFY_INVOICE,
    )

    assert result is False


# TEST 3: Invalid permission must be denied.


def test_invalid_permission_is_denied():

    result = role_has_permission(
        MembershipRole.OWNER,
        "invoice.delete",
    )

    assert result is False


# TEST 4: Viewer cannot verify invoices.


def test_viewer_cannot_verify_invoice():

    assert (
        role_has_permission(
            MembershipRole.VIEWER,
            Permission.VERIFY_INVOICE,
        )
        is False
    )


# TEST 5: Contributor cannot edit documents.


def test_contributor_cannot_edit_documents():

    assert (
        role_has_permission(
            MembershipRole.CONTRIBUTOR,
            Permission.UPDATE_DOCUMENT,
        )
        is False
    )


# TEST 6: Editor cannot manage workspace.


def test_editor_cannot_manage_workspace():

    assert (
        role_has_permission(
            MembershipRole.EDITOR,
            Permission.MANAGE_WORKSPACE,
        )
        is False
    )


# TEST 7: Administrator cannot assign roles.


def test_administrator_cannot_assign_roles():

    assert (
        role_has_permission(
            MembershipRole.ADMINISTRATOR,
            Permission.ASSIGN_ROLES,
        )
        is False
    )


# TEST 8: Owner can verify invoices.


def test_owner_can_verify_invoice():

    assert (
        role_has_permission(
            MembershipRole.OWNER,
            Permission.VERIFY_INVOICE,
        )
        is True
    )
