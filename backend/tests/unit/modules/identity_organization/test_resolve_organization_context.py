from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)

# --------------------------------------------------
# FAKE REPOSITORIES
# --------------------------------------------------


class FakeLookupRepository:
    def __init__(self, result):
        self.result = result
        self.looked_up_ids = []

    def get_by_id(self, entity_id):
        self.looked_up_ids.append(entity_id)
        return self.result


class FakeMembershipRepository:
    def __init__(self, membership):
        self.membership = membership
        self.looked_up_ids = []

    def get_by_user_and_organization(
        self,
        user_id,
        organization_id,
    ):
        self.looked_up_ids.append((user_id, organization_id))
        return self.membership


class FakeUnitOfWork:
    def __init__(self, user, organization, membership):

        self.users = FakeLookupRepository(user)
        self.organizations = FakeLookupRepository(organization)
        self.memberships = FakeMembershipRepository(membership)

        self.commit_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def commit(self):
        self.commit_calls += 1


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------


def create_membership(
    user_id,
    organization_id,
    status="active",
):

    now = datetime.now(timezone.utc)

    return Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
        status=status,
        created_at=now,
        updated_at=now,
    )


def create_setup(user, organization, membership):

    uow = FakeUnitOfWork(
        user=user,
        organization=organization,
        membership=membership,
    )

    use_case = ResolveOrganizationContext(
        unit_of_work_factory=lambda: uow,
    )

    return use_case, uow


# --------------------------------------------------
# TEST 1: SUCCESSFUL CONTEXT RESOLUTION
# --------------------------------------------------


def test_resolve_organization_context_success():

    user_id = uuid4()
    organization_id = uuid4()

    user = SimpleNamespace(id=user_id)
    organization = SimpleNamespace(id=organization_id)

    membership = create_membership(
        user_id,
        organization_id,
    )

    use_case, uow = create_setup(
        user=user,
        organization=organization,
        membership=membership,
    )

    result = use_case.execute(
        user_id=user_id,
        organization_id=organization_id,
    )

    assert isinstance(result, OrganizationContext)

    assert result.user_id == user_id
    assert result.organization_id == organization_id
    assert result.membership_id == membership.id
    assert result.role == MembershipRole.EDITOR

    assert uow.commit_calls == 0


# --------------------------------------------------
# TEST 2: REJECT MISSING USER
# --------------------------------------------------


def test_reject_missing_user():

    user_id = uuid4()
    organization_id = uuid4()

    use_case, _ = create_setup(
        user=None,
        organization=SimpleNamespace(id=organization_id),
        membership=None,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )


# --------------------------------------------------
# TEST 3: REJECT MISSING ORGANIZATION
# --------------------------------------------------


def test_reject_missing_organization():

    user_id = uuid4()
    organization_id = uuid4()

    use_case, _ = create_setup(
        user=SimpleNamespace(id=user_id),
        organization=None,
        membership=None,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )


# --------------------------------------------------
# TEST 4: REJECT MISSING MEMBERSHIP
# --------------------------------------------------


def test_reject_missing_membership():

    user_id = uuid4()
    organization_id = uuid4()

    use_case, _ = create_setup(
        user=SimpleNamespace(id=user_id),
        organization=SimpleNamespace(id=organization_id),
        membership=None,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )


# --------------------------------------------------
# TEST 5: REJECT INACTIVE MEMBERSHIP
# --------------------------------------------------


def test_reject_inactive_membership():

    user_id = uuid4()
    organization_id = uuid4()

    membership = create_membership(
        user_id,
        organization_id,
        status="inactive",
    )

    use_case, _ = create_setup(
        user=SimpleNamespace(id=user_id),
        organization=SimpleNamespace(id=organization_id),
        membership=membership,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )


# --------------------------------------------------
# TEST 6: REJECT MEMBERSHIP BELONGING TO ANOTHER USER
# --------------------------------------------------


def test_reject_membership_belonging_to_another_user():

    user_id = uuid4()
    organization_id = uuid4()

    membership = create_membership(
        uuid4(),
        organization_id,
    )

    use_case, _ = create_setup(
        user=SimpleNamespace(id=user_id),
        organization=SimpleNamespace(id=organization_id),
        membership=membership,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )


# --------------------------------------------------
# TEST 7: REJECT MEMBERSHIP BELONGING TO ANOTHER ORGANIZATION
# --------------------------------------------------


def test_reject_membership_belonging_to_another_organization():

    user_id = uuid4()
    organization_id = uuid4()

    membership = create_membership(
        user_id,
        uuid4(),
    )

    use_case, _ = create_setup(
        user=SimpleNamespace(id=user_id),
        organization=SimpleNamespace(id=organization_id),
        membership=membership,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            user_id=user_id,
            organization_id=organization_id,
        )
