from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.use_cases.get_organization_member import (
    GetOrganizationMember,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)

# ============================================================
# FAKE MEMBERSHIP REPOSITORY
# ============================================================


class FakeMembershipRepository:
    def __init__(self, membership):

        self.membership = membership
        self.lookup_arguments = []

    def get_by_id_for_organization(
        self,
        membership_id,
        organization_id,
    ):

        self.lookup_arguments.append((membership_id, organization_id))

        if self.membership is None:
            return None

        if self.membership.id != membership_id:
            return None

        if self.membership.organization_id != organization_id:
            return None

        return self.membership


# ============================================================
# FAKE USER REPOSITORY
# ============================================================


class FakeUserRepository:
    def __init__(self, user):

        self.user = user
        self.lookup_arguments = []

    def get_by_id(self, user_id):

        self.lookup_arguments.append(user_id)

        if self.user is None:
            return None

        if self.user.id != user_id:
            return None

        return self.user


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(self, membership, user):

        self.memberships = FakeMembershipRepository(membership)

        self.users = FakeUserRepository(user)

        self.commit_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def commit(self):
        self.commit_calls += 1


# ============================================================
# TEST HELPERS
# ============================================================


def create_context(
    organization_id=None,
):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=organization_id or uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.ADMINISTRATOR,
    )


def create_user(user_id=None):

    now = datetime.now(timezone.utc)

    return User(
        id=user_id or uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress(f"{uuid4().hex}@example.com"),
        password_hash="test-password-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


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


def create_setup(membership, user):

    uow = FakeUnitOfWork(
        membership=membership,
        user=user,
    )

    use_case = GetOrganizationMember(
        unit_of_work_factory=lambda: uow,
    )

    return use_case, uow


# ============================================================
# TEST 1: SUCCESSFUL MEMBER DETAILS RETRIEVAL
# ============================================================


def test_get_organization_member_success():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
    )

    use_case, uow = create_setup(
        membership,
        user,
    )

    result = use_case.execute(
        context=context,
        membership_id=membership.id,
    )

    assert result.membership_id == membership.id

    assert result.user_id == user.id

    assert result.full_name == user.full_name

    assert result.email == user.email.value

    assert result.role == MembershipRole.EDITOR

    assert result.status == "active"

    assert result.joined_at == membership.created_at

    assert uow.memberships.lookup_arguments == [
        (membership.id, context.organization_id)
    ]

    assert uow.users.lookup_arguments == [user.id]

    assert uow.commit_calls == 0


# ============================================================
# TEST 2: MEMBERSHIP NOT FOUND
# ============================================================


def test_get_organization_member_not_found():

    context = create_context()

    use_case, uow = create_setup(
        membership=None,
        user=None,
    )

    result = use_case.execute(
        context=context,
        membership_id=uuid4(),
    )

    assert result is None

    assert uow.users.lookup_arguments == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 3: CROSS-ORGANIZATION MEMBERSHIP IS NOT RETURNED
# ============================================================


def test_get_organization_member_another_organization():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        uuid4(),
    )

    use_case, uow = create_setup(
        membership,
        user,
    )

    result = use_case.execute(
        context=context,
        membership_id=membership.id,
    )

    assert result is None

    assert uow.memberships.lookup_arguments == [
        (membership.id, context.organization_id)
    ]

    assert uow.users.lookup_arguments == []


# ============================================================
# TEST 4: MEMBERSHIP FROM ANOTHER ID IS NOT RETURNED
# ============================================================


def test_get_organization_member_invalid_membership_id():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
    )

    use_case, _ = create_setup(
        membership,
        user,
    )

    result = use_case.execute(
        context=context,
        membership_id=uuid4(),
    )

    assert result is None


# ============================================================
# TEST 5: INACTIVE MEMBERSHIP CAN BE RETRIEVED
# ============================================================


def test_get_inactive_organization_member():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
        status="inactive",
    )

    use_case, _ = create_setup(
        membership,
        user,
    )

    result = use_case.execute(
        context=context,
        membership_id=membership.id,
    )

    assert result is not None

    assert result.status == "inactive"


# ============================================================
# TEST 6: MISSING ASSOCIATED USER IS A DATA INTEGRITY ERROR
# ============================================================


def test_get_organization_member_missing_user():

    context = create_context()

    membership = create_membership(
        uuid4(),
        context.organization_id,
    )

    use_case, _ = create_setup(
        membership,
        user=None,
    )

    with pytest.raises(
        RuntimeError,
        match="A membership references a user",
    ):
        use_case.execute(
            context=context,
            membership_id=membership.id,
        )


# ============================================================
# TEST 7: USE CASE DOES NOT COMMIT
# ============================================================


def test_get_organization_member_does_not_commit():

    context = create_context()

    use_case, uow = create_setup(
        membership=None,
        user=None,
    )

    use_case.execute(
        context=context,
        membership_id=uuid4(),
    )

    assert uow.commit_calls == 0
