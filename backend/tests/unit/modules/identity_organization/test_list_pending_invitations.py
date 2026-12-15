
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.use_cases.list_pending_invitations import (
    ListPendingInvitations,
)

from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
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

from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)

from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================

class FakeInvitationRepository:

    def __init__(self, invitations):

        self.invitations = invitations

        self.page_calls = []
        self.count_calls = []

    def get_pending_page_by_organization(
        self,
        organization_id,
        now,
        offset,
        limit,
    ):

        self.page_calls.append(
            {
                "organization_id": organization_id,
                "now": now,
                "offset": offset,
                "limit": limit,
            }
        )

        filtered = [
            invitation
            for invitation in self.invitations
            if (
                invitation.organization_id == organization_id
                and invitation.status == InvitationStatus.PENDING
                and invitation.expires_at > now
            )
        ]

        filtered.sort(
            key=lambda invitation: (
                invitation.created_at,
                invitation.id,
            )
        )

        return filtered[offset:offset + limit]

    def count_pending_by_organization(
        self,
        organization_id,
        now,
    ):

        self.count_calls.append(
            (organization_id, now)
        )

        return sum(
            invitation.organization_id == organization_id
            and invitation.status == InvitationStatus.PENDING
            and invitation.expires_at > now
            for invitation in self.invitations
        )


# ============================================================
# FAKE MEMBERSHIP REPOSITORY
# ============================================================

class FakeMembershipRepository:

    def __init__(self, memberships):

        self.memberships = memberships
        self.bulk_calls = []

    def get_by_ids_for_organization(
        self,
        membership_ids,
        organization_id,
    ):

        self.bulk_calls.append(
            {
                "membership_ids": list(membership_ids),
                "organization_id": organization_id,
            }
        )

        requested_ids = set(membership_ids)

        return [
            membership
            for membership in self.memberships
            if (
                membership.id in requested_ids
                and membership.organization_id == organization_id
            )
        ]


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

        return [
            user
            for user in self.users
            if user.id in requested_ids
        ]


# ============================================================
# FAKE UNIT OF WORK
# ============================================================

class FakeUnitOfWork:

    def __init__(
        self,
        invitations,
        memberships,
        users,
    ):

        self.invitations = FakeInvitationRepository(
            invitations
        )

        self.memberships = FakeMembershipRepository(
            memberships
        )

        self.users = FakeUserRepository(
            users
        )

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


def create_user(user_id=None):

    now = datetime.now(timezone.utc)

    return User(
        id=user_id or uuid4(),
        full_name="Ahmad Nasr",
        email=EmailAddress(
            f"{uuid4().hex}@example.com"
        ),
        password_hash="test-password-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def create_membership(
    user_id,
    organization_id,
):

    now = datetime.now(timezone.utc)

    return Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
        status="active",
        created_at=now,
        updated_at=now,
    )


def create_invitation(
    organization_id,
    inviter_membership_id,
    now,
    *,
    email=None,
    status=InvitationStatus.PENDING,
    created_at=None,
    expires_at=None,
):

    created_at = created_at or (
        now - timedelta(days=1)
    )

    expires_at = expires_at or (
        now + timedelta(days=6)
    )

    return Invitation(
        id=uuid4(),
        organization_id=organization_id,
        invited_email=EmailAddress(
            email or f"{uuid4().hex}@example.com"
        ),
        invited_by_membership_id=inviter_membership_id,
        assigned_role=MembershipRole.EDITOR,
        token_hash=uuid4().hex * 2,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )


def create_setup(
    invitations,
    memberships,
    users,
):

    uow = FakeUnitOfWork(
        invitations=invitations,
        memberships=memberships,
        users=users,
    )

    use_case = ListPendingInvitations(
        unit_of_work_factory=lambda: uow,
    )

    return use_case, uow


# ============================================================
# TEST 1: SUCCESSFUL PENDING INVITATION LISTING
# ============================================================

def test_list_pending_invitations_success():

    now = datetime.now(timezone.utc)

    context = create_context()

    inviter_user = create_user()

    inviter_membership = create_membership(
        inviter_user.id,
        context.organization_id,
    )

    invitation = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
        email="sarah@example.com",
    )

    use_case, uow = create_setup(
        invitations=[invitation],
        memberships=[inviter_membership],
        users=[inviter_user],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 1

    item = result.items[0]

    assert item.invitation_id == invitation.id

    assert item.invited_email == "sarah@example.com"

    assert item.assigned_role == MembershipRole.EDITOR

    assert item.status == InvitationStatus.PENDING

    assert item.invited_by is not None

    assert item.invited_by.user_id == inviter_user.id

    assert item.invited_by.full_name == inviter_user.full_name

    assert item.invited_by.email == inviter_user.email.value

    assert item.created_at == invitation.created_at

    assert item.expires_at == invitation.expires_at

    assert result.total_items == 1

    assert result.total_pages == 1

    assert result.has_next is False

    assert result.has_previous is False

    assert uow.commit_calls == 0


# ============================================================
# TEST 2: ONLY VALID PENDING INVITATIONS ARE RETURNED
# ============================================================

def test_list_pending_invitations_excludes_other_statuses():

    now = datetime.now(timezone.utc)

    context = create_context()

    inviter_user = create_user()

    inviter_membership = create_membership(
        inviter_user.id,
        context.organization_id,
    )

    valid_invitation = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
    )

    expired_pending = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
        created_at=now - timedelta(days=8),
        expires_at=now - timedelta(days=1),
    )

    accepted = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
        status=InvitationStatus.ACCEPTED,
    )

    revoked = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
        status=InvitationStatus.REVOKED,
    )

    expired_status = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
        status=InvitationStatus.EXPIRED,
        created_at=now - timedelta(days=8),
        expires_at=now - timedelta(days=1),
    )

    use_case, _ = create_setup(
        invitations=[
            valid_invitation,
            expired_pending,
            accepted,
            revoked,
            expired_status,
        ],
        memberships=[inviter_membership],
        users=[inviter_user],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 1

    assert result.items[0].invitation_id == valid_invitation.id

    assert result.items[0].status == InvitationStatus.PENDING


# ============================================================
# TEST 3: INVITATIONS ARE ORGANIZATION-SCOPED
# ============================================================

def test_list_pending_invitations_organization_isolation():

    now = datetime.now(timezone.utc)

    context = create_context()

    other_organization_id = uuid4()

    inviter_user = create_user()

    inviter_membership = create_membership(
        inviter_user.id,
        context.organization_id,
    )

    own_invitation = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
    )

    other_invitation = create_invitation(
        other_organization_id,
        uuid4(),
        now,
    )

    use_case, uow = create_setup(
        invitations=[
            own_invitation,
            other_invitation,
        ],
        memberships=[inviter_membership],
        users=[inviter_user],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 1

    assert result.items[0].invitation_id == own_invitation.id

    assert uow.invitations.page_calls[0][
        "organization_id"
    ] == context.organization_id


# ============================================================
# TEST 4: INVITATION PAGINATION
# ============================================================

def test_list_pending_invitations_pagination():

    now = datetime.now(timezone.utc)

    context = create_context()

    inviter_user = create_user()

    inviter_membership = create_membership(
        inviter_user.id,
        context.organization_id,
    )

    invitations = []

    base_time = now - timedelta(days=2)

    for index in range(5):

        invitations.append(
            create_invitation(
                context.organization_id,
                inviter_membership.id,
                now,
                created_at=base_time + timedelta(minutes=index),
            )
        )

    use_case, uow = create_setup(
        invitations=invitations,
        memberships=[inviter_membership],
        users=[inviter_user],
    )

    result = use_case.execute(
        context=context,
        page=2,
        page_size=2,
        now=now,
    )

    assert len(result.items) == 2

    assert result.page == 2

    assert result.page_size == 2

    assert result.total_items == 5

    assert result.total_pages == 3

    assert result.has_next is True

    assert result.has_previous is True

    assert uow.invitations.page_calls[0]["offset"] == 2

    assert uow.invitations.page_calls[0]["limit"] == 2


# ============================================================
# TEST 5: MISSING INVITER MEMBERSHIP
# ============================================================

def test_list_pending_invitation_without_inviter_membership():

    now = datetime.now(timezone.utc)

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
        uuid4(),
        now,
    )

    use_case, _ = create_setup(
        invitations=[invitation],
        memberships=[],
        users=[],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 1

    assert result.items[0].invited_by is None


# ============================================================
# TEST 6: MISSING INVITER USER
# ============================================================

def test_list_pending_invitation_without_inviter_user():

    now = datetime.now(timezone.utc)

    context = create_context()

    missing_user_id = uuid4()

    inviter_membership = create_membership(
        missing_user_id,
        context.organization_id,
    )

    invitation = create_invitation(
        context.organization_id,
        inviter_membership.id,
        now,
    )

    use_case, _ = create_setup(
        invitations=[invitation],
        memberships=[inviter_membership],
        users=[],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 1

    assert result.items[0].invited_by is None


# ============================================================
# TEST 7: BULK INVITER MEMBERSHIP RETRIEVAL
# ============================================================

def test_list_pending_invitations_uses_bulk_membership_retrieval():

    now = datetime.now(timezone.utc)

    context = create_context()

    inviter_users = [
        create_user(),
        create_user(),
        create_user(),
    ]

    inviter_memberships = [
        create_membership(
            user.id,
            context.organization_id,
        )
        for user in inviter_users
    ]

    invitations = [
        create_invitation(
            context.organization_id,
            membership.id,
            now,
        )
        for membership in inviter_memberships
    ]

    use_case, uow = create_setup(
        invitations=invitations,
        memberships=inviter_memberships,
        users=inviter_users,
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 3

    assert len(uow.memberships.bulk_calls) == 1

    assert set(
        uow.memberships.bulk_calls[0]["membership_ids"]
    ) == {
        membership.id
        for membership in inviter_memberships
    }

    assert uow.memberships.bulk_calls[0][
        "organization_id"
    ] == context.organization_id


# ============================================================
# TEST 8: BULK INVITER USER RETRIEVAL
# ============================================================

def test_list_pending_invitations_uses_bulk_user_retrieval():

    now = datetime.now(timezone.utc)

    context = create_context()

    inviter_users = [
        create_user(),
        create_user(),
        create_user(),
    ]

    inviter_memberships = [
        create_membership(
            user.id,
            context.organization_id,
        )
        for user in inviter_users
    ]

    invitations = [
        create_invitation(
            context.organization_id,
            membership.id,
            now,
        )
        for membership in inviter_memberships
    ]

    use_case, uow = create_setup(
        invitations=invitations,
        memberships=inviter_memberships,
        users=inviter_users,
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert len(result.items) == 3

    assert len(uow.users.bulk_calls) == 1

    assert set(uow.users.bulk_calls[0]) == {
        user.id
        for user in inviter_users
    }


# ============================================================
# TEST 9: EMPTY INVITATION LIST
# ============================================================

def test_list_pending_invitations_empty():

    now = datetime.now(timezone.utc)

    context = create_context()

    use_case, _ = create_setup(
        invitations=[],
        memberships=[],
        users=[],
    )

    result = use_case.execute(
        context=context,
        now=now,
    )

    assert result.items == []

    assert result.total_items == 0

    assert result.total_pages == 0

    assert result.has_next is False

    assert result.has_previous is False


# ============================================================
# TEST 10: INVALID PAGE
# ============================================================

@pytest.mark.parametrize(
    "page",
    [0, -1],
)
def test_list_pending_invitations_invalid_page(page):

    context = create_context()

    use_case, _ = create_setup([], [], [])

    with pytest.raises(
        ValueError,
        match="Page must be greater than or equal to 1.",
    ):

        use_case.execute(
            context=context,
            page=page,
        )


# ============================================================
# TEST 11: INVALID PAGE SIZE
# ============================================================

@pytest.mark.parametrize(
    "page_size",
    [0, -1, 101],
)
def test_list_pending_invitations_invalid_page_size(page_size):

    context = create_context()

    use_case, _ = create_setup([], [], [])

    with pytest.raises(
        ValueError,
        match="Page size must be between 1 and 100.",
    ):

        use_case.execute(
            context=context,
            page_size=page_size,
        )


# ============================================================
# TEST 12: NAIVE TIMESTAMP IS REJECTED
# ============================================================

def test_list_pending_invitations_rejects_naive_timestamp():

    context = create_context()

    use_case, _ = create_setup([], [], [])

    with pytest.raises(
        ValueError,
        match="Pending invitation listing timestamp must be timezone-aware.",
    ):

        use_case.execute(
            context=context,
            now=datetime.now(),
        )


# ============================================================
# TEST 13: READ-ONLY USE CASE DOES NOT COMMIT
# ============================================================

def test_list_pending_invitations_does_not_commit():

    now = datetime.now(timezone.utc)

    context = create_context()

    use_case, uow = create_setup([], [], [])

    use_case.execute(
        context=context,
        now=now,
    )

    assert uow.commit_calls == 0
