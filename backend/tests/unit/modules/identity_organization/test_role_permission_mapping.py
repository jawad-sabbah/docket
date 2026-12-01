import pytest

from app.modules.identity_organization.domain.services.role_permission_mapping import (
    ROLE_PERMISSIONS,
    get_permissions_for_role,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)

# TEST 1: Every role has an explicit permission mapping


def test_all_roles_have_permission_mapping():

    assert set(ROLE_PERMISSIONS.keys()) == set(MembershipRole)


# TEST 2: Verify the approved permissions for all five roles


@pytest.mark.parametrize(
    "role, expected_permissions",
    [
        (
            MembershipRole.OWNER,
            frozenset(Permission),
        ),
        (
            MembershipRole.ADMINISTRATOR,
            frozenset(Permission)
            - {
                Permission.INVITE_MEMBERS,
                Permission.ASSIGN_ROLES,
            },
        ),
        (
            MembershipRole.EDITOR,
            frozenset(Permission)
            - {
                Permission.INVITE_MEMBERS,
                Permission.ASSIGN_ROLES,
                Permission.MANAGE_WORKSPACE,
            },
        ),
        (
            MembershipRole.CONTRIBUTOR,
            frozenset(
                {
                    Permission.UPLOAD_DOCUMENT,
                    Permission.VIEW_DOCUMENT,
                    Permission.SEARCH_DOCUMENTS,
                    Permission.USE_AI_ASSISTANT,
                }
            ),
        ),
        (
            MembershipRole.VIEWER,
            frozenset(
                {
                    Permission.VIEW_DOCUMENT,
                    Permission.SEARCH_DOCUMENTS,
                    Permission.USE_AI_ASSISTANT,
                }
            ),
        ),
    ],
)
def test_role_permissions_match_approved_matrix(
    role,
    expected_permissions,
):

    assert get_permissions_for_role(role) == expected_permissions


# TEST 3: Unknown roles receive no permissions


def test_unknown_role_has_no_permissions():

    permissions = get_permissions_for_role("unknown")

    assert permissions == frozenset()


# TEST 4: Role-permission mapping cannot be modified


def test_role_permission_mapping_is_immutable():

    with pytest.raises(TypeError):
        ROLE_PERMISSIONS[MembershipRole.VIEWER] = frozenset()


# TEST 5: Individual permission sets cannot be modified


def test_role_permission_sets_are_immutable():

    permissions = get_permissions_for_role(MembershipRole.VIEWER)

    with pytest.raises(AttributeError):
        permissions.add(Permission.VERIFY_INVOICE)


# TEST 6: Invoice verification is explicitly granted


def test_invoice_verification_permission_is_explicit():

    for role in (
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
    ):
        permissions = get_permissions_for_role(role)

        assert Permission.VERIFY_INVOICE in permissions

    for role in (
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ):
        permissions = get_permissions_for_role(role)

        assert Permission.VERIFY_INVOICE not in permissions


# TEST 7: Contributors and viewers can view searched documents


@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_search_roles_can_also_view_documents(role):

    permissions = get_permissions_for_role(role)

    assert Permission.SEARCH_DOCUMENTS in permissions
    assert Permission.VIEW_DOCUMENT in permissions
