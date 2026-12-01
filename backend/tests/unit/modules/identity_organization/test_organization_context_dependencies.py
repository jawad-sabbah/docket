from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api import dependencies


class FakeResolveOrganizationContext:
    def __init__(self, result=None, error=None):

        self.result = result
        self.error = error
        self.received_user_id = None
        self.received_organization_id = None
        self.calls = 0

    def execute(self, *, user_id, organization_id):

        self.calls += 1

        self.received_user_id = user_id
        self.received_organization_id = organization_id

        if self.error is not None:
            raise self.error

        return self.result


# --------------------------------------------------
# TEST 1: DEPENDENCY CREATION
# --------------------------------------------------


def test_get_resolve_organization_context():

    use_case = dependencies.get_resolve_organization_context()

    assert isinstance(use_case, ResolveOrganizationContext)


# --------------------------------------------------
# TEST 2: UNIT OF WORK INJECTION
# --------------------------------------------------


def test_resolve_organization_context_unit_of_work():

    use_case = dependencies.get_resolve_organization_context()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# --------------------------------------------------
# TEST 3: SUCCESSFUL ORGANIZATION CONTEXT RESOLUTION
# --------------------------------------------------


def test_get_organization_context_success():

    user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()
    session_id = uuid4()

    current_user = AuthenticateUserOutput(
        user_id=user_id,
        session_id=session_id,
        full_name="Ahmad",
        email="ahmad@example.com",
    )

    expected_context = OrganizationContext(
        user_id=user_id,
        organization_id=organization_id,
        membership_id=membership_id,
        role=MembershipRole.EDITOR,
    )

    fake_use_case = FakeResolveOrganizationContext(
        result=expected_context,
    )

    result = dependencies.get_organization_context(
        organization_id=organization_id,
        current_user=current_user,
        use_case=fake_use_case,
    )

    assert result is expected_context

    assert fake_use_case.calls == 1

    assert fake_use_case.received_user_id == user_id

    assert fake_use_case.received_organization_id == organization_id


# --------------------------------------------------
# TEST 4: REJECT INVALID ORGANIZATION CONTEXT
# --------------------------------------------------


def test_get_organization_context_invalid_context():

    user_id = uuid4()
    organization_id = uuid4()

    current_user = AuthenticateUserOutput(
        user_id=user_id,
        session_id=uuid4(),
        full_name="Ahmad",
        email="ahmad@example.com",
    )

    fake_use_case = FakeResolveOrganizationContext(
        error=InvalidOrganizationContextError("Organization access is unavailable."),
    )

    with pytest.raises(HTTPException) as exc_info:
        dependencies.get_organization_context(
            organization_id=organization_id,
            current_user=current_user,
            use_case=fake_use_case,
        )

    assert exc_info.value.status_code == 403

    assert exc_info.value.detail == "Organization access denied."

    assert fake_use_case.calls == 1
