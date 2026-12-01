from uuid import uuid4

import pytest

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


@pytest.fixture
def authorization_service():

    return AuthorizationService()


def create_context(role):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=role,
    )


# --------------------------------------------------
# TEST 1-10: AUTHORIZATION BY ROLE AND PERMISSION
# --------------------------------------------------


@pytest.mark.parametrize(
    "role, permission, expected",
    [
        # Owner
        (
            MembershipRole.OWNER,
            Permission.VERIFY_INVOICE,
            True,
        ),
        # Administrator
        (
            MembershipRole.ADMINISTRATOR,
            Permission.MANAGE_WORKSPACE,
            True,
        ),
        (
            MembershipRole.ADMINISTRATOR,
            Permission.INVITE_MEMBERS,
            False,
        ),
        # Editor
        (
            MembershipRole.EDITOR,
            Permission.UPDATE_DOCUMENT,
            True,
        ),
        (
            MembershipRole.EDITOR,
            Permission.MANAGE_WORKSPACE,
            False,
        ),
        # Contributor
        (
            MembershipRole.CONTRIBUTOR,
            Permission.UPLOAD_DOCUMENT,
            True,
        ),
        (
            MembershipRole.CONTRIBUTOR,
            Permission.SEARCH_DOCUMENTS,
            True,
        ),
        (
            MembershipRole.CONTRIBUTOR,
            Permission.UPDATE_DOCUMENT,
            False,
        ),
        # Viewer
        (
            MembershipRole.VIEWER,
            Permission.VIEW_DOCUMENT,
            True,
        ),
        (
            MembershipRole.VIEWER,
            Permission.VERIFY_INVOICE,
            False,
        ),
    ],
)
def test_authorization_service_by_role(
    authorization_service,
    role,
    permission,
    expected,
):

    context = create_context(role)

    result = authorization_service.has_permission(
        context=context,
        permission=permission,
    )

    assert result is expected


# --------------------------------------------------
# TEST 11: INVALID ORGANIZATION CONTEXT
# --------------------------------------------------


def test_invalid_context_is_denied(authorization_service):

    result = authorization_service.has_permission(
        context=None,
        permission=Permission.VIEW_DOCUMENT,
    )

    assert result is False


# --------------------------------------------------
# TEST 12: INVALID PERMISSION
# --------------------------------------------------


def test_invalid_permission_is_denied(authorization_service):

    context = create_context(MembershipRole.OWNER)

    result = authorization_service.has_permission(
        context=context,
        permission="invoice.delete",
    )

    assert result is False


# --------------------------------------------------
# TEST 13: INVALID ROLE
# --------------------------------------------------


def test_invalid_role_is_denied(authorization_service):

    context = create_context("super_admin")

    result = authorization_service.has_permission(
        context=context,
        permission=Permission.VIEW_DOCUMENT,
    )

    assert result is False
