from uuid import uuid4

import pytest
from fastapi import HTTPException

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
from app.modules.identity_organization.presentation.api import (
    authorization_dependencies,
)


# --------------------------------------------------
# FAKE CHECK PERMISSION USE CASE
# --------------------------------------------------

class FakeCheckPermission:

    def __init__(self, result):

        self.result = result
        self.calls = 0

        self.received_context = None
        self.received_permission = None

    def execute(self, *, context, permission):

        self.calls += 1

        self.received_context = context
        self.received_permission = permission

        return self.result


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def create_context(role=MembershipRole.EDITOR):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=role,
    )


# --------------------------------------------------
# TEST 1: AUTHORIZATION SERVICE PROVIDER
# --------------------------------------------------

def test_get_authorization_service():

    service = (
        authorization_dependencies.get_authorization_service()
    )

    assert isinstance(service, AuthorizationService)


# --------------------------------------------------
# TEST 2: CHECK PERMISSION PROVIDER
# --------------------------------------------------

def test_get_check_permission():

    service = AuthorizationService()

    use_case = (
        authorization_dependencies.get_check_permission(
            authorization_service=service,
        )
    )

    assert isinstance(use_case, CheckPermission)

    assert use_case._authorization_service is service


# --------------------------------------------------
# TEST 3: PERMISSION DEPENDENCY CREATION
# --------------------------------------------------

def test_require_permission_returns_dependency():

    dependency = (
        authorization_dependencies.require_permission(
            Permission.VERIFY_INVOICE
        )
    )

    assert callable(dependency)


# --------------------------------------------------
# TEST 4: ALLOW AUTHORIZED USER
# --------------------------------------------------

def test_require_permission_allows_access():

    context = create_context(MembershipRole.EDITOR)

    fake_use_case = FakeCheckPermission(
        result=True,
    )

    dependency = (
        authorization_dependencies.require_permission(
            Permission.VERIFY_INVOICE
        )
    )

    result = dependency(
        context=context,
        use_case=fake_use_case,
    )

    assert result is None

    assert fake_use_case.calls == 1


# --------------------------------------------------
# TEST 5: DENY UNAUTHORIZED USER
# --------------------------------------------------

def test_require_permission_denies_access():

    context = create_context(MembershipRole.VIEWER)

    fake_use_case = FakeCheckPermission(
        result=False,
    )

    dependency = (
        authorization_dependencies.require_permission(
            Permission.VERIFY_INVOICE
        )
    )

    with pytest.raises(HTTPException) as exc_info:

        dependency(
            context=context,
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 403

    assert exc_info.value.detail == (
        "Insufficient permissions."
    )

    assert fake_use_case.calls == 1


# --------------------------------------------------
# TEST 6: CORRECT CONTEXT IS PASSED
# --------------------------------------------------

def test_require_permission_passes_correct_context():

    context = create_context()

    fake_use_case = FakeCheckPermission(
        result=True,
    )

    dependency = (
        authorization_dependencies.require_permission(
            Permission.UPDATE_DOCUMENT
        )
    )

    dependency(
        context=context,
        use_case=fake_use_case,
    )

    assert fake_use_case.received_context is context


# --------------------------------------------------
# TEST 7: CORRECT PERMISSION IS PASSED
# --------------------------------------------------

def test_require_permission_passes_correct_permission():

    context = create_context()

    fake_use_case = FakeCheckPermission(
        result=True,
    )

    dependency = (
        authorization_dependencies.require_permission(
            Permission.VERIFY_INVOICE
        )
    )

    dependency(
        context=context,
        use_case=fake_use_case,
    )

    assert (
        fake_use_case.received_permission
        == Permission.VERIFY_INVOICE
    )


# --------------------------------------------------
# TEST 8: UNKNOWN PERMISSION IS DENIED
# --------------------------------------------------


def test_require_permission_denies_unknown_permission():

    context = create_context(MembershipRole.OWNER)

    use_case = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    dependency = (
        authorization_dependencies.require_permission(
            "invoice.delete"
        )
    )

    with pytest.raises(HTTPException) as exc_info:

        dependency(
            context=context,
            use_case=use_case,
        )

    assert exc_info.value.status_code == 403
