from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
)
from app.modules.identity_organization.application.use_cases.update_member_role import (
    UpdateMemberRole,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidMembershipRoleError,
    LastActiveOrganizationOwnerError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OrganizationOwnerModificationNotAllowedError,
    OwnerRoleAssignmentNotAllowedError,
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

# ============================================================
# FAKE ORGANIZATION REPOSITORY
# ============================================================


class FakeOrganizationRepository:
    def __init__(self, organization_id, status="active"):

        self.organization_id = organization_id
        self.status = status
        self.lock_calls = []

    def get_by_id_for_update(self, organization_id):

        self.lock_calls.append(organization_id)

        if organization_id != self.organization_id:
            return None

        if self.status is None:
            return None

        return SimpleNamespace(
            id=self.organization_id,
            status=self.status,
        )


# ============================================================
# FAKE MEMBERSHIP REPOSITORY
# ============================================================


class FakeMembershipRepository:
    def __init__(self, memberships):

        self.memberships = {membership.id: membership for membership in memberships}

        self.lock_calls = []
        self.owner_count_calls = []
        self.update_calls = []

    def get_by_id_for_update(
        self,
        membership_id,
        organization_id,
    ):

        self.lock_calls.append((membership_id, organization_id))

        membership = self.memberships.get(membership_id)

        if membership is None:
            return None

        if membership.organization_id != organization_id:
            return None

        return membership

    def count_active_owners_by_organization(
        self,
        organization_id,
    ):

        self.owner_count_calls.append(organization_id)

        return sum(
            membership.organization_id == organization_id
            and membership.role == MembershipRole.OWNER
            and membership.status == "active"
            for membership in self.memberships.values()
        )

    def update_for_organization(
        self,
        membership,
        organization_id,
    ):

        self.update_calls.append((membership, organization_id))

        if membership.organization_id != organization_id:
            raise ValueError("Membership organization does not match.")

        self.memberships[membership.id] = membership


# ============================================================
# FAKE PERMISSION CHECKER
# ============================================================


class FakePermissionChecker:
    def __init__(self, allowed=True):

        self.allowed = allowed
        self.calls = []

    def execute(self, *, context, permission):

        self.calls.append(
            {
                "context": context,
                "permission": permission,
            }
        )

        return self.allowed


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(
        self,
        organization_id,
        memberships,
        *,
        organization_status="active",
    ):

        self.organizations = FakeOrganizationRepository(
            organization_id,
            organization_status,
        )

        self.memberships = FakeMembershipRepository(memberships)

        self.commit_calls = 0
        self.rollback_calls = 0

    def __enter__(self):

        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):

        if exc_type is not None:
            self.rollback_calls += 1

        return False

    def commit(self):

        self.commit_calls += 1


# ============================================================
# TEST HELPERS
# ============================================================


def create_membership(
    *,
    user_id=None,
    organization_id=None,
    membership_id=None,
    role=MembershipRole.EDITOR,
    status="active",
):

    now = datetime.now(timezone.utc)

    return Membership(
        id=membership_id or uuid4(),
        user_id=user_id or uuid4(),
        organization_id=organization_id or uuid4(),
        role=role,
        status=status,
        created_at=now,
        updated_at=now,
    )


def create_context(actor_membership, role=None):

    return OrganizationContext(
        user_id=actor_membership.user_id,
        organization_id=actor_membership.organization_id,
        membership_id=actor_membership.id,
        role=role or actor_membership.role,
    )


def create_setup(
    organization_id,
    memberships,
    *,
    permission_allowed=True,
    organization_status="active",
):

    uow = FakeUnitOfWork(
        organization_id,
        memberships,
        organization_status=organization_status,
    )

    permission_checker = FakePermissionChecker(allowed=permission_allowed)

    def uow_factory():
        return uow

    use_case = UpdateMemberRole(
        unit_of_work_factory=uow_factory,
        permission_checker=permission_checker,
    )

    return use_case, uow, permission_checker


# ============================================================
# TEST 1: SUCCESSFUL ROLE UPDATE
# ============================================================


def test_update_member_role_success():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
    )

    context = create_context(actor)

    now = datetime.now(timezone.utc) + timedelta(minutes=5)

    use_case, uow, checker = create_setup(
        organization_id,
        [actor, target],
    )

    result = use_case.execute(
        membership_id=target.id,
        new_role=MembershipRole.CONTRIBUTOR,
        context=context,
        now=now,
    )

    assert target.role == MembershipRole.CONTRIBUTOR

    assert target.status == "active"

    assert target.updated_at == now

    assert result.acting_user_id == actor.user_id

    assert result.organization_id == organization_id

    assert result.membership_id == target.id

    assert result.previous_role == MembershipRole.EDITOR

    assert result.new_role == MembershipRole.CONTRIBUTOR

    assert result.modified_at == now

    assert uow.commit_calls == 1

    assert uow.rollback_calls == 0

    assert len(checker.calls) == 1

    assert checker.calls[0]["permission"] == Permission.ASSIGN_ROLES


# ============================================================
# TEST 2: PERMISSION USES CURRENT DATABASE ROLE
# ============================================================


def test_update_role_uses_refreshed_actor_role():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
    )

    # The original context contains a stale role.
    context = create_context(
        actor,
        role=MembershipRole.VIEWER,
    )

    use_case, _, checker = create_setup(
        organization_id,
        [actor, target],
    )

    use_case.execute(
        membership_id=target.id,
        new_role=MembershipRole.VIEWER,
        context=context,
        now=datetime.now(timezone.utc),
    )

    assert checker.calls[0]["context"].role == MembershipRole.OWNER


# ============================================================
# TEST 3: ASSIGN ROLES PERMISSION IS REQUIRED
# ============================================================


def test_update_member_role_permission_denied():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor, target],
        permission_allowed=False,
    )

    with pytest.raises(MembershipPermissionDeniedError):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.CONTRIBUTOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.role == MembershipRole.EDITOR

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1

    assert checker.calls[0]["permission"] == Permission.ASSIGN_ROLES


# ============================================================
# TEST 4: INVALID ORGANIZATION CONTEXT
# ============================================================


def test_update_member_role_invalid_context():

    organization_id = uuid4()

    use_case, uow, _ = create_setup(
        organization_id,
        [],
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=uuid4(),
            new_role=MembershipRole.EDITOR,
            context=None,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 5: INACTIVE ACTOR CANNOT UPDATE ROLES
# ============================================================


def test_update_role_rejects_inactive_actor():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
        status="inactive",
    )

    target = create_membership(
        organization_id=organization_id,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.CONTRIBUTOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 6: ACTING USER MUST MATCH MEMBERSHIP OWNER
# ============================================================


def test_update_role_rejects_actor_user_mismatch():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
    )

    context = OrganizationContext(
        user_id=uuid4(),
        organization_id=organization_id,
        membership_id=actor.id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.CONTRIBUTOR,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 7: ORGANIZATION MUST BE ACTIVE
# ============================================================


def test_update_role_rejects_inactive_organization():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
        organization_status="inactive",
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=uuid4(),
            new_role=MembershipRole.EDITOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 8: TARGET MEMBERSHIP NOT FOUND
# ============================================================


def test_update_member_role_not_found():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(MembershipNotFoundError):
        use_case.execute(
            membership_id=uuid4(),
            new_role=MembershipRole.EDITOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1


# ============================================================
# TEST 9: CROSS-ORGANIZATION TARGET IS NOT FOUND
# ============================================================


def test_update_member_role_cross_organization():

    organization_a = uuid4()
    organization_b = uuid4()

    actor = create_membership(
        organization_id=organization_a,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_b,
    )

    use_case, uow, _ = create_setup(
        organization_a,
        [actor, target],
    )

    with pytest.raises(MembershipNotFoundError):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.CONTRIBUTOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.role == MembershipRole.EDITOR

    assert uow.commit_calls == 0


# ============================================================
# TEST 10: INACTIVE TARGET CANNOT BE MODIFIED
# ============================================================


def test_update_member_role_inactive_target():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
        status="inactive",
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(MembershipNotActiveError):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.CONTRIBUTOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.role == MembershipRole.EDITOR

    assert uow.commit_calls == 0


# ============================================================
# TEST 11: OWNER CANNOT BE ASSIGNED
# ============================================================


def test_update_member_role_rejects_owner_assignment():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(OwnerRoleAssignmentNotAllowedError):
        use_case.execute(
            membership_id=uuid4(),
            new_role=MembershipRole.OWNER,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 12: INVALID ROLE IS REJECTED
# ============================================================


def test_update_member_role_invalid_role():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(InvalidMembershipRoleError):
        use_case.execute(
            membership_id=uuid4(),
            new_role="super_admin",
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 13: NAIVE TIMESTAMP IS REJECTED
# ============================================================


def test_update_member_role_rejects_naive_timestamp():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(
        ValueError,
        match="Membership role update timestamp must be timezone-aware.",
    ):
        use_case.execute(
            membership_id=uuid4(),
            new_role=MembershipRole.EDITOR,
            context=create_context(actor),
            now=datetime.now(),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 14: LAST OWNER CANNOT DEMOTE THEMSELVES
# ============================================================


def test_last_owner_cannot_demote_self():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    context = create_context(actor)

    use_case, uow, _ = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(LastActiveOrganizationOwnerError):
        use_case.execute(
            membership_id=actor.id,
            new_role=MembershipRole.EDITOR,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert actor.role == MembershipRole.OWNER

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1


# ============================================================
# TEST 15: ADMINISTRATOR CANNOT MODIFY OWNER MEMBERSHIP
# ============================================================


def test_administrator_cannot_modify_owner_membership():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    # Permission is deliberately allowed here to isolate
    # the additional domain ownership safeguard.
    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(
        OrganizationOwnerModificationNotAllowedError,
    ):
        use_case.execute(
            membership_id=target.id,
            new_role=MembershipRole.EDITOR,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.role == MembershipRole.OWNER

    assert uow.commit_calls == 0


# ============================================================
# TEST 16: OWNER CAN DEMOTE ANOTHER OWNER IF ONE REMAINS
# ============================================================


def test_owner_can_demote_another_owner():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    result = use_case.execute(
        membership_id=target.id,
        new_role=MembershipRole.ADMINISTRATOR,
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert target.role == MembershipRole.ADMINISTRATOR

    assert result.previous_role == MembershipRole.OWNER

    assert result.new_role == MembershipRole.ADMINISTRATOR

    assert uow.commit_calls == 1


# ============================================================
# TEST 17: OWNER CAN DEMOTE THEMSELVES IF ANOTHER OWNER REMAINS
# ============================================================


def test_owner_can_demote_self_if_another_owner_remains():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    another_owner = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, another_owner],
    )

    result = use_case.execute(
        membership_id=actor.id,
        new_role=MembershipRole.ADMINISTRATOR,
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert actor.role == MembershipRole.ADMINISTRATOR

    assert another_owner.role == MembershipRole.OWNER

    assert result.previous_role == MembershipRole.OWNER

    assert uow.commit_calls == 1


# ============================================================
# TEST 18: OWNER COUNT IS NOT CHECKED FOR NON-OWNER TARGET
# ============================================================


def test_owner_count_not_checked_for_non_owner_target():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    use_case.execute(
        membership_id=target.id,
        new_role=MembershipRole.VIEWER,
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert uow.memberships.owner_count_calls == []

    assert uow.commit_calls == 1
