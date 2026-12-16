from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
)
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.exceptions import (
    LastActiveOrganizationOwnerError,
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OrganizationOwnerModificationNotAllowedError,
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

    use_case = RemoveOrganizationMember(
        unit_of_work_factory=uow_factory,
        permission_checker=permission_checker,
    )

    return use_case, uow, permission_checker


# ============================================================
# TEST 1: SUCCESSFUL MEMBER REMOVAL
# ============================================================


def test_remove_organization_member_success():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
    )

    context = create_context(actor)

    now = datetime.now(timezone.utc)

    use_case, uow, checker = create_setup(
        organization_id,
        [actor, target],
    )

    result = use_case.execute(
        membership_id=target.id,
        context=context,
        now=now,
    )

    assert target.status == "inactive"

    assert target.role == MembershipRole.EDITOR

    assert target.updated_at == now

    assert result.acting_user_id == actor.user_id

    assert result.organization_id == organization_id

    assert result.membership_id == target.id

    assert result.previous_role == MembershipRole.EDITOR

    assert result.previous_status == "active"

    assert result.new_status == "inactive"

    assert result.removed_at == now

    assert uow.commit_calls == 1

    assert uow.rollback_calls == 0

    assert checker.calls[0]["permission"] == Permission.MANAGE_WORKSPACE


# ============================================================
# TEST 2: MEMBERSHIP IDENTITY IS PRESERVED
# ============================================================


def test_remove_member_preserves_membership_identity():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
        role=MembershipRole.CONTRIBUTOR,
    )

    original_id = target.id
    original_user_id = target.user_id
    original_organization_id = target.organization_id
    original_created_at = target.created_at
    original_role = target.role

    use_case, _, _ = create_setup(
        organization_id,
        [actor, target],
    )

    use_case.execute(
        membership_id=target.id,
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert target.id == original_id

    assert target.user_id == original_user_id

    assert target.organization_id == original_organization_id

    assert target.created_at == original_created_at

    assert target.role == original_role

    assert target.status == "inactive"


# ============================================================
# TEST 3: MANAGE WORKSPACE PERMISSION IS REQUIRED
# ============================================================


def test_remove_member_permission_denied():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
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
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "active"

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1

    assert checker.calls[0]["permission"] == Permission.MANAGE_WORKSPACE


# ============================================================
# TEST 4: PERMISSION USES CURRENT DATABASE ROLE
# ============================================================


def test_remove_member_uses_refreshed_actor_role():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
    )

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
        context=context,
        now=datetime.now(timezone.utc),
    )

    assert checker.calls[0]["context"].role == (MembershipRole.ADMINISTRATOR)


# ============================================================
# TEST 5: INVALID ORGANIZATION CONTEXT
# ============================================================


def test_remove_member_invalid_context():

    organization_id = uuid4()

    use_case, uow, _ = create_setup(
        organization_id,
        [],
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=uuid4(),
            context=None,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 6: INACTIVE ACTOR CANNOT REMOVE MEMBERS
# ============================================================


def test_remove_member_rejects_inactive_actor():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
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
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert target.status == "active"

    assert uow.commit_calls == 0


# ============================================================
# TEST 7: ORGANIZATION MUST BE ACTIVE
# ============================================================


def test_remove_member_rejects_inactive_organization():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
        organization_status="inactive",
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            membership_id=uuid4(),
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 8: TARGET MEMBERSHIP NOT FOUND
# ============================================================


def test_remove_member_not_found():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(MembershipNotFoundError):
        use_case.execute(
            membership_id=uuid4(),
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1


# ============================================================
# TEST 9: CROSS-ORGANIZATION MEMBERSHIP IS NOT FOUND
# ============================================================


def test_remove_member_cross_organization():

    organization_a = uuid4()
    organization_b = uuid4()

    actor = create_membership(
        organization_id=organization_a,
        role=MembershipRole.ADMINISTRATOR,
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
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "active"

    assert uow.commit_calls == 0


# ============================================================
# TEST 10: ALREADY INACTIVE MEMBERSHIP CANNOT BE REMOVED
# ============================================================


def test_remove_already_inactive_membership():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
        status="inactive",
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(MembershipAlreadyInactiveError):
        use_case.execute(
            membership_id=target.id,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "inactive"

    assert uow.commit_calls == 0


# ============================================================
# TEST 11: INVALID MEMBERSHIP STATE CANNOT BE REMOVED
# ============================================================


def test_remove_member_invalid_status():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
        status="suspended",
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
    )

    with pytest.raises(MembershipNotActiveError):
        use_case.execute(
            membership_id=target.id,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "suspended"

    assert uow.commit_calls == 0


# ============================================================
# TEST 12: LAST OWNER CANNOT REMOVE THEMSELVES
# ============================================================


def test_last_owner_cannot_remove_self():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(LastActiveOrganizationOwnerError):
        use_case.execute(
            membership_id=actor.id,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert actor.status == "active"

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1


# ============================================================
# TEST 13: ADMINISTRATOR CANNOT REMOVE OWNER
# ============================================================


def test_administrator_cannot_remove_owner():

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
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "active"

    assert uow.commit_calls == 0


# ============================================================
# TEST 14: OWNER CAN REMOVE ANOTHER OWNER IF ONE REMAINS
# ============================================================


def test_owner_can_remove_another_owner():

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
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert target.status == "inactive"

    assert target.role == MembershipRole.OWNER

    assert result.previous_role == MembershipRole.OWNER

    assert result.previous_status == "active"

    assert result.new_status == "inactive"

    assert uow.commit_calls == 1


# ============================================================
# TEST 15: OWNER CAN REMOVE THEMSELVES IF ANOTHER OWNER REMAINS
# ============================================================


def test_owner_can_remove_self_if_another_owner_remains():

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
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert actor.status == "inactive"

    assert another_owner.status == "active"

    assert result.membership_id == actor.id

    assert uow.commit_calls == 1


# ============================================================
# TEST 16: ADMINISTRATOR CAN REMOVE THEMSELVES SAFELY
# ============================================================


def test_administrator_can_remove_self_if_owner_remains():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    owner = create_membership(
        organization_id=organization_id,
        role=MembershipRole.OWNER,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, owner],
    )

    use_case.execute(
        membership_id=actor.id,
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert actor.status == "inactive"

    assert owner.status == "active"

    assert uow.commit_calls == 1


# ============================================================
# TEST 17: OWNER COUNT IS NOT CHECKED FOR NON-OWNER TARGET
# ============================================================


def test_remove_non_owner_does_not_count_owners():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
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
        context=create_context(actor),
        now=datetime.now(timezone.utc),
    )

    assert uow.memberships.owner_count_calls == []

    assert uow.commit_calls == 1


# ============================================================
# TEST 18: INVALID MEMBERSHIP IDENTIFIER
# ============================================================


def test_remove_member_invalid_membership_id():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(MembershipNotFoundError):
        use_case.execute(
            membership_id="invalid-uuid",
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 19: NAIVE TIMESTAMP IS REJECTED
# ============================================================


def test_remove_member_rejects_naive_timestamp():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    use_case, uow, checker = create_setup(
        organization_id,
        [actor],
    )

    with pytest.raises(
        ValueError,
        match="Membership removal timestamp must be timezone-aware.",
    ):
        use_case.execute(
            membership_id=uuid4(),
            context=create_context(actor),
            now=datetime.now(),
        )

    assert checker.calls == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 20: PERMISSION FAILURE ROLLS BACK
# ============================================================


def test_remove_member_permission_failure_rolls_back():

    organization_id = uuid4()

    actor = create_membership(
        organization_id=organization_id,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_membership(
        organization_id=organization_id,
    )

    use_case, uow, _ = create_setup(
        organization_id,
        [actor, target],
        permission_allowed=False,
    )

    with pytest.raises(MembershipPermissionDeniedError):
        use_case.execute(
            membership_id=target.id,
            context=create_context(actor),
            now=datetime.now(timezone.utc),
        )

    assert target.status == "active"

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1
