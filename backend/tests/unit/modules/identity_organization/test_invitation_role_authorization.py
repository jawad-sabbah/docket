from uuid import uuid4

import pytest

from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)
from app.modules.identity_organization.presentation.api.schemas.invitation_schema import (
    CreateInvitationRequest,
)

# ============================================================
# TEST HELPER
# ============================================================


def create_context(role):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=role,
    )


@pytest.fixture
def permission_checker():

    return CheckPermission(
        authorization_service=AuthorizationService(),
    )


# ============================================================
# TEST 1: OWNER CAN INVITE EMPLOYEES
# ============================================================


def test_owner_can_invite_members(permission_checker):

    context = create_context(MembershipRole.OWNER)

    result = permission_checker.execute(
        context=context,
        permission=Permission.INVITE_MEMBERS,
    )

    assert result is True


# ============================================================
# TEST 2: OWNER CAN ASSIGN ROLES
# ============================================================


def test_owner_can_assign_roles(permission_checker):

    context = create_context(MembershipRole.OWNER)

    result = permission_checker.execute(
        context=context,
        permission=Permission.ASSIGN_ROLES,
    )

    assert result is True


# ============================================================
# TEST 3: NON-OWNERS CANNOT INVITE OR ASSIGN ROLES
# ============================================================


@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
@pytest.mark.parametrize(
    "permission",
    [
        Permission.INVITE_MEMBERS,
        Permission.ASSIGN_ROLES,
    ],
)
def test_non_owner_cannot_manage_invitations(
    permission_checker,
    role,
    permission,
):

    context = create_context(role)

    result = permission_checker.execute(
        context=context,
        permission=permission,
    )

    assert result is False


# ============================================================
# TEST 4: OWNER CAN ASSIGN ALL FIVE APPROVED ROLES
# ============================================================


@pytest.mark.parametrize(
    "assigned_role",
    [
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_owner_can_assign_all_approved_roles(
    permission_checker,
    assigned_role,
):

    context = create_context(MembershipRole.OWNER)

    request = CreateInvitationRequest(
        invited_email="sarah@example.com",
        assigned_role=assigned_role,
    )

    assert request.assigned_role == assigned_role

    assert (
        permission_checker.execute(
            context=context,
            permission=Permission.ASSIGN_ROLES,
        )
        is True
    )


# ============================================================
# TEST 5: OWNER CAN INVITE ANOTHER OWNER
# ============================================================


def test_owner_can_invite_another_owner(permission_checker):

    context = create_context(MembershipRole.OWNER)

    request = CreateInvitationRequest(
        invited_email="another.owner@example.com",
        assigned_role=MembershipRole.OWNER,
    )

    assert request.assigned_role == MembershipRole.OWNER

    assert (
        permission_checker.execute(
            context=context,
            permission=Permission.INVITE_MEMBERS,
        )
        is True
    )

    assert (
        permission_checker.execute(
            context=context,
            permission=Permission.ASSIGN_ROLES,
        )
        is True
    )


# ============================================================
# TEST 6: ONLY FIVE APPROVED ROLES EXIST
# ============================================================


def test_invitation_supports_exactly_five_approved_roles():

    assert {role.value for role in MembershipRole} == {
        "owner",
        "administrator",
        "editor",
        "contributor",
        "viewer",
    }
