from uuid import uuid4

from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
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

# --------------------------------------------------
# FAKE AUTHORIZATION SERVICE
# --------------------------------------------------


class FakeAuthorizationService:
    def __init__(self, result):

        self.result = result
        self.calls = 0

        self.received_context = None
        self.received_permission = None

    def has_permission(self, *, context, permission):

        self.calls += 1

        self.received_context = context
        self.received_permission = permission

        return self.result


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------


def create_context(role):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=role,
    )


def create_use_case(result):

    fake_service = FakeAuthorizationService(result)

    use_case = CheckPermission(
        authorization_service=fake_service,
    )

    return use_case, fake_service


# --------------------------------------------------
# TEST 1: PERMISSION IS GRANTED
# --------------------------------------------------


def test_check_permission_allowed():

    context = create_context(MembershipRole.EDITOR)

    use_case, fake_service = create_use_case(True)

    result = use_case.execute(
        context=context,
        permission=Permission.VERIFY_INVOICE,
    )

    assert result is True
    assert fake_service.calls == 1


# --------------------------------------------------
# TEST 2: PERMISSION IS DENIED
# --------------------------------------------------


def test_check_permission_denied():

    context = create_context(MembershipRole.VIEWER)

    use_case, fake_service = create_use_case(False)

    result = use_case.execute(
        context=context,
        permission=Permission.VERIFY_INVOICE,
    )

    assert result is False
    assert fake_service.calls == 1


# --------------------------------------------------
# TEST 3: CORRECT CONTEXT IS PASSED
# --------------------------------------------------


def test_check_permission_passes_correct_context():

    context = create_context(MembershipRole.EDITOR)

    use_case, fake_service = create_use_case(True)

    use_case.execute(
        context=context,
        permission=Permission.UPDATE_DOCUMENT,
    )

    assert fake_service.received_context is context


# --------------------------------------------------
# TEST 4: CORRECT PERMISSION IS PASSED
# --------------------------------------------------


def test_check_permission_passes_correct_permission():

    context = create_context(MembershipRole.EDITOR)

    use_case, fake_service = create_use_case(True)

    use_case.execute(
        context=context,
        permission=Permission.VERIFY_INVOICE,
    )

    assert fake_service.received_permission == Permission.VERIFY_INVOICE


# --------------------------------------------------
# TEST 5: SERVICE IS CALLED ONLY ONCE
# --------------------------------------------------


def test_check_permission_calls_service_once():

    context = create_context(MembershipRole.OWNER)

    use_case, fake_service = create_use_case(True)

    use_case.execute(
        context=context,
        permission=Permission.VIEW_DOCUMENT,
    )

    assert fake_service.calls == 1


# --------------------------------------------------
# TEST 6: SERVICE DEPENDENCY IS INJECTED
# --------------------------------------------------


def test_check_permission_uses_injected_service():

    fake_service = FakeAuthorizationService(True)

    use_case = CheckPermission(
        authorization_service=fake_service,
    )

    assert use_case._authorization_service is fake_service
