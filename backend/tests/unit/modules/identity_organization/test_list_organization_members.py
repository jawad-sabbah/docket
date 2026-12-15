from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.organization_member_dto import (
    ListOrganizationMembersOutput,
    OrganizationMemberOutput,
)
from app.modules.identity_organization.application.use_cases.list_organization_members import (
    ListOrganizationMembers,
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
    def __init__(self, memberships, total=None):

        self.memberships = memberships
        self.total = total

        self.page_calls = []
        self.count_calls = []

    def get_page_by_organization(
        self,
        organization_id,
        offset,
        limit,
    ):

        self.page_calls.append(
            {
                "organization_id": organization_id,
                "offset": offset,
                "limit": limit,
            }
        )

        filtered = [
            membership
            for membership in self.memberships
            if membership.organization_id == organization_id
        ]

        return filtered[offset : offset + limit]

    def count_by_organization(self, organization_id):

        self.count_calls.append(organization_id)

        if self.total is not None:
            return self.total

        return sum(
            membership.organization_id == organization_id
            for membership in self.memberships
        )


# ============================================================
# FAKE USER REPOSITORY
# ============================================================


class FakeUserRepository:
    def __init__(self, users):

        self.users = users
        self.bulk_calls = []

    def get_by_ids(self, user_ids):

        self.bulk_calls.append(list(user_ids))

        requested_ids = set(user_ids)

        return [user for user in self.users if user.id in requested_ids]


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(self, memberships, users):

        self.memberships = FakeMembershipRepository(memberships)

        self.users = FakeUserRepository(users)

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


def create_context(organization_id=None):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=organization_id or uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.ADMINISTRATOR,
    )


def create_user(user_id=None, email=None):

    now = datetime.now(timezone.utc)

    return User(
        id=user_id or uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress(email or f"{uuid4().hex}@example.com"),
        password_hash="test-password-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def create_membership(
    user_id,
    organization_id,
    role=MembershipRole.EDITOR,
    status="active",
    created_at=None,
):

    now = datetime.now(timezone.utc)

    return Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=role,
        status=status,
        created_at=created_at or now,
        updated_at=now,
    )


def create_setup(
    memberships,
    users,
    total=None,
):

    uow = FakeUnitOfWork(
        memberships=memberships,
        users=users,
    )

    use_case = ListOrganizationMembers(
        unit_of_work_factory=lambda: uow,
    )

    return use_case, uow


# ============================================================
# TEST 1: SUCCESSFUL MEMBER LISTING
# ============================================================


def test_list_organization_members_success():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
    )

    use_case, uow = create_setup(
        memberships=[membership],
        users=[user],
    )

    result = use_case.execute(
        context=context,
    )

    assert isinstance(result, ListOrganizationMembersOutput)

    assert len(result.items) == 1

    member = result.items[0]

    assert isinstance(member, OrganizationMemberOutput)

    assert member.membership_id == membership.id

    assert member.user_id == user.id

    assert member.full_name == user.full_name

    assert member.email == user.email.value

    assert member.role == MembershipRole.EDITOR

    assert member.status == "active"

    assert member.joined_at == membership.created_at

    assert result.page == 1

    assert result.page_size == 20

    assert result.total_items == 1

    assert result.total_pages == 1

    assert result.has_next is False

    assert result.has_previous is False

    assert uow.commit_calls == 0


# ============================================================
# TEST 2: MEMBERS ARE RETRIEVED USING ORGANIZATION CONTEXT
# ============================================================


def test_list_members_uses_context_organization():

    context = create_context()

    other_organization_id = uuid4()

    user_one = create_user()
    user_two = create_user()

    membership_one = create_membership(
        user_one.id,
        context.organization_id,
    )

    membership_two = create_membership(
        user_two.id,
        other_organization_id,
    )

    use_case, uow = create_setup(
        memberships=[
            membership_one,
            membership_two,
        ],
        users=[
            user_one,
            user_two,
        ],
    )

    result = use_case.execute(
        context=context,
    )

    assert len(result.items) == 1

    assert result.items[0].membership_id == membership_one.id

    assert uow.memberships.page_calls[0]["organization_id"] == context.organization_id

    assert uow.memberships.count_calls == [context.organization_id]


# ============================================================
# TEST 3: PAGINATION PARAMETERS ARE APPLIED
# ============================================================


def test_list_organization_members_pagination():

    context = create_context()

    memberships = []
    users = []

    base_time = datetime.now(timezone.utc)

    for index in range(5):
        user = create_user()

        membership = create_membership(
            user.id,
            context.organization_id,
            created_at=base_time + timedelta(minutes=index),
        )

        users.append(user)
        memberships.append(membership)

    use_case, uow = create_setup(
        memberships=memberships,
        users=users,
    )

    result = use_case.execute(
        context=context,
        page=2,
        page_size=2,
    )

    assert len(result.items) == 2

    assert result.page == 2

    assert result.page_size == 2

    assert result.total_items == 5

    assert result.total_pages == 3

    assert result.has_next is True

    assert result.has_previous is True

    assert uow.memberships.page_calls[0]["offset"] == 2

    assert uow.memberships.page_calls[0]["limit"] == 2


# ============================================================
# TEST 4: LAST PAGE CONTAINS REMAINING MEMBERS
# ============================================================


def test_list_organization_members_last_page():

    context = create_context()

    memberships = []
    users = []

    for _ in range(5):
        user = create_user()

        users.append(user)

        memberships.append(
            create_membership(
                user.id,
                context.organization_id,
            )
        )

    use_case, _ = create_setup(
        memberships=memberships,
        users=users,
    )

    result = use_case.execute(
        context=context,
        page=3,
        page_size=2,
    )

    assert len(result.items) == 1

    assert result.page == 3

    assert result.total_pages == 3

    assert result.has_next is False

    assert result.has_previous is True


# ============================================================
# TEST 5: EMPTY ORGANIZATION MEMBERS
# ============================================================


def test_list_organization_members_empty():

    context = create_context()

    use_case, _ = create_setup(
        memberships=[],
        users=[],
    )

    result = use_case.execute(
        context=context,
    )

    assert result.items == []

    assert result.total_items == 0

    assert result.total_pages == 0

    assert result.has_next is False

    assert result.has_previous is False


# ============================================================
# TEST 6: INVALID PAGE IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "page",
    [0, -1],
)
def test_list_organization_members_invalid_page(page):

    context = create_context()

    use_case, _ = create_setup([], [])

    with pytest.raises(
        ValueError,
        match="Page must be greater than or equal to 1.",
    ):
        use_case.execute(
            context=context,
            page=page,
        )


# ============================================================
# TEST 7: INVALID PAGE SIZE IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "page_size",
    [0, -1, 101],
)
def test_list_organization_members_invalid_page_size(page_size):

    context = create_context()

    use_case, _ = create_setup([], [])

    with pytest.raises(
        ValueError,
        match="Page size must be between 1 and 100.",
    ):
        use_case.execute(
            context=context,
            page_size=page_size,
        )


# ============================================================
# TEST 8: MISSING ASSOCIATED USER IS A DATA INTEGRITY ERROR
# ============================================================


def test_list_members_missing_user():

    context = create_context()

    membership = create_membership(
        uuid4(),
        context.organization_id,
    )

    use_case, _ = create_setup(
        memberships=[membership],
        users=[],
    )

    with pytest.raises(
        RuntimeError,
        match="A membership references a user",
    ):
        use_case.execute(
            context=context,
        )


# ============================================================
# TEST 9: USER RETRIEVAL IS BULK
# ============================================================


def test_list_members_uses_bulk_user_retrieval():

    context = create_context()

    users = [
        create_user(),
        create_user(),
        create_user(),
    ]

    memberships = [
        create_membership(
            user.id,
            context.organization_id,
        )
        for user in users
    ]

    use_case, uow = create_setup(
        memberships=memberships,
        users=users,
    )

    result = use_case.execute(
        context=context,
    )

    assert len(result.items) == 3

    assert len(uow.users.bulk_calls) == 1

    assert set(uow.users.bulk_calls[0]) == {user.id for user in users}


# ============================================================
# TEST 10: READ-ONLY USE CASE DOES NOT COMMIT
# ============================================================


def test_list_organization_members_does_not_commit():

    context = create_context()

    use_case, uow = create_setup([], [])

    use_case.execute(context=context)

    assert uow.commit_calls == 0
