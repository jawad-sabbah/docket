from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.exceptions import (
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotInactiveError,
    OwnerRoleAssignmentNotAllowedError,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


# Helper: Create Membership
def create_membership(role=MembershipRole.OWNER, status="active"):

    now = datetime.now(timezone.utc)

    return Membership(
        id=uuid4(),
        user_id=uuid4(),
        organization_id=uuid4(),
        role=role,
        status=status,
        created_at=now,
        updated_at=now,
    )


# TEST 1: Create membership successfully
def test_create_membership():

    membership = create_membership()

    assert membership.id is not None
    assert membership.user_id is not None
    assert membership.organization_id is not None

    assert membership.role == MembershipRole.OWNER

    assert membership.status == "active"

    assert membership.created_at is not None
    assert membership.updated_at is not None


# TEST 2: Membership preserves its attributes
def test_membership_attributes():

    membership_id = uuid4()
    user_id = uuid4()
    organization_id = uuid4()
    now = datetime.now(timezone.utc)

    membership = Membership(
        id=membership_id,
        user_id=user_id,
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
        status="active",
        created_at=now,
        updated_at=now,
    )

    assert membership.id == membership_id
    assert membership.user_id == user_id
    assert membership.organization_id == organization_id
    assert membership.role == MembershipRole.EDITOR
    assert membership.status == "active"
    assert membership.created_at == now
    assert membership.updated_at == now


# TEST 3: String role is converted into MembershipRole
@pytest.mark.parametrize(
    "role",
    [
        "owner",
        "administrator",
        "editor",
        "contributor",
        "viewer",
    ],
)
def test_membership_converts_string_role(role):

    membership = create_membership(role=role)

    assert isinstance(
        membership.role,
        MembershipRole,
    )

    assert membership.role.value == role


# TEST 4: Invalid role rejected by entity
def test_membership_invalid_role():

    with pytest.raises(
        ValueError,
        match="Invalid membership role.",
    ):
        create_membership(role="super_admin")


# TEST 5: Different memberships have different IDs
def test_memberships_have_distinct_ids():

    membership_one = create_membership()
    membership_two = create_membership()

    assert membership_one.id != membership_two.id


# TEST 6: Same user can belong to different organizations
def test_user_can_have_multiple_memberships():

    user_id = uuid4()

    now = datetime.now(timezone.utc)

    membership_one = Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=uuid4(),
        role=MembershipRole.OWNER,
        status="active",
        created_at=now,
        updated_at=now,
    )

    membership_two = Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=uuid4(),
        role=MembershipRole.EDITOR,
        status="active",
        created_at=now,
        updated_at=now,
    )

    assert membership_one.user_id == membership_two.user_id

    assert membership_one.organization_id != membership_two.organization_id


# ============================================================
# TEST 7: REACTIVATE INACTIVE MEMBERSHIP
# ============================================================


def test_reactivate_inactive_membership():

    membership = create_membership(
        status="inactive",
    )

    now = membership.updated_at + timedelta(minutes=5)

    membership.reactivate(
        role=MembershipRole.EDITOR,
        now=now,
    )

    assert membership.status == "active"

    assert membership.role == MembershipRole.EDITOR

    assert membership.updated_at == now


# ============================================================
# TEST 8: REACTIVATION PRESERVES MEMBERSHIP IDENTITY
# ============================================================


def test_reactivation_preserves_membership_identity():

    membership = create_membership(
        status="inactive",
    )

    original_id = membership.id
    original_user_id = membership.user_id
    original_organization_id = membership.organization_id
    original_created_at = membership.created_at

    now = membership.updated_at + timedelta(minutes=5)

    membership.reactivate(
        role=MembershipRole.CONTRIBUTOR,
        now=now,
    )

    assert membership.id == original_id

    assert membership.user_id == original_user_id

    assert membership.organization_id == original_organization_id

    assert membership.created_at == original_created_at


# ============================================================
# TEST 9: REACTIVATION CONVERTS STRING ROLE
# ============================================================


def test_reactivation_converts_string_role():

    membership = create_membership(
        status="inactive",
    )

    now = membership.updated_at + timedelta(minutes=5)

    membership.reactivate(
        role="viewer",
        now=now,
    )

    assert membership.role == MembershipRole.VIEWER

    assert isinstance(membership.role, MembershipRole)


# ============================================================
# TEST 10: ACTIVE MEMBERSHIP CANNOT BE REACTIVATED
# ============================================================


def test_active_membership_cannot_be_reactivated():

    membership = create_membership(
        status="active",
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(MembershipNotInactiveError):
        membership.reactivate(
            role=MembershipRole.EDITOR,
            now=now,
        )


# ============================================================
# TEST 11: INVALID ROLE CANNOT BE ASSIGNED DURING REACTIVATION
# ============================================================


def test_reactivation_rejects_invalid_role():

    membership = create_membership(
        status="inactive",
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(
        ValueError,
        match="Invalid membership role.",
    ):
        membership.reactivate(
            role="super_admin",
            now=now,
        )


# ============================================================
# TEST 12: CHANGE ACTIVE MEMBERSHIP ROLE
# ============================================================


def test_change_membership_role():

    membership = create_membership(
        role=MembershipRole.EDITOR,
    )

    now = membership.updated_at + timedelta(minutes=5)

    membership.change_role(
        new_role=MembershipRole.ADMINISTRATOR,
        now=now,
    )

    assert membership.role == MembershipRole.ADMINISTRATOR

    assert membership.status == "active"

    assert membership.updated_at == now


# ============================================================
# TEST 13: ROLE CHANGE PRESERVES MEMBERSHIP IDENTITY
# ============================================================


def test_change_role_preserves_membership_identity():

    membership = create_membership(
        role=MembershipRole.EDITOR,
    )

    original_id = membership.id
    original_user_id = membership.user_id
    original_organization_id = membership.organization_id
    original_created_at = membership.created_at

    now = membership.updated_at + timedelta(minutes=5)

    membership.change_role(
        new_role=MembershipRole.CONTRIBUTOR,
        now=now,
    )

    assert membership.id == original_id

    assert membership.user_id == original_user_id

    assert membership.organization_id == original_organization_id

    assert membership.created_at == original_created_at


# ============================================================
# TEST 14: ROLE CHANGE ACCEPTS STRING ROLE
# ============================================================


def test_change_role_converts_string_role():

    membership = create_membership()

    now = membership.updated_at + timedelta(minutes=5)

    membership.change_role(
        new_role="viewer",
        now=now,
    )

    assert membership.role == MembershipRole.VIEWER

    assert isinstance(membership.role, MembershipRole)


# ============================================================
# TEST 15: OWNER CANNOT BE ASSIGNED THROUGH ROLE UPDATE
# ============================================================


def test_change_role_rejects_owner_assignment():

    membership = create_membership(
        role=MembershipRole.EDITOR,
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(OwnerRoleAssignmentNotAllowedError):
        membership.change_role(
            new_role=MembershipRole.OWNER,
            now=now,
        )

    assert membership.role == MembershipRole.EDITOR


# ============================================================
# TEST 16: INVALID ROLE IS REJECTED
# ============================================================


def test_change_role_rejects_invalid_role():

    membership = create_membership()

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(
        ValueError,
        match="Invalid membership role.",
    ):
        membership.change_role(
            new_role="super_admin",
            now=now,
        )


# ============================================================
# TEST 17: INACTIVE MEMBERSHIP CANNOT CHANGE ROLE
# ============================================================


def test_inactive_membership_cannot_change_role():

    membership = create_membership(
        status="inactive",
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(MembershipNotActiveError):
        membership.change_role(
            new_role=MembershipRole.EDITOR,
            now=now,
        )


# ============================================================
# TEST 18: ROLE CHANGE REQUIRES TIMEZONE-AWARE TIMESTAMP
# ============================================================


def test_change_role_rejects_naive_timestamp():

    membership = create_membership()

    original_role = membership.role
    original_updated_at = membership.updated_at

    with pytest.raises(
        ValueError,
        match="Membership modification timestamp must be timezone-aware.",
    ):
        membership.change_role(
            new_role=MembershipRole.EDITOR,
            now=datetime.now(),
        )

    assert membership.role == original_role

    assert membership.updated_at == original_updated_at


# ============================================================
# TEST 19: DEACTIVATE ACTIVE MEMBERSHIP
# ============================================================


def test_deactivate_active_membership():

    membership = create_membership(
        status="active",
    )

    now = membership.updated_at + timedelta(minutes=5)

    membership.deactivate(now=now)

    assert membership.status == "inactive"

    assert membership.updated_at == now


# ============================================================
# TEST 20: DEACTIVATION PRESERVES MEMBERSHIP IDENTITY
# ============================================================


def test_deactivation_preserves_membership_identity():

    membership = create_membership(
        role=MembershipRole.EDITOR,
    )

    original_id = membership.id
    original_user_id = membership.user_id
    original_organization_id = membership.organization_id
    original_created_at = membership.created_at
    original_role = membership.role

    now = membership.updated_at + timedelta(minutes=5)

    membership.deactivate(now=now)

    assert membership.id == original_id

    assert membership.user_id == original_user_id

    assert membership.organization_id == original_organization_id

    assert membership.created_at == original_created_at

    assert membership.role == original_role

    assert membership.status == "inactive"


# ============================================================
# TEST 21: ALREADY INACTIVE MEMBERSHIP CANNOT BE DEACTIVATED
# ============================================================


def test_deactivate_already_inactive_membership():

    membership = create_membership(
        status="inactive",
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(MembershipAlreadyInactiveError):
        membership.deactivate(now=now)


# ============================================================
# TEST 22: DEACTIVATION REQUIRES TIMEZONE-AWARE TIMESTAMP
# ============================================================


def test_deactivate_rejects_naive_timestamp():

    membership = create_membership()

    original_status = membership.status
    original_updated_at = membership.updated_at

    with pytest.raises(
        ValueError,
        match="Membership modification timestamp must be timezone-aware.",
    ):
        membership.deactivate(
            now=datetime.now(),
        )

    assert membership.status == original_status

    assert membership.updated_at == original_updated_at


# ============================================================
# TEST 23: INVALID MEMBERSHIP STATUS CANNOT BE DEACTIVATED
# ============================================================


def test_deactivate_rejects_invalid_status():

    membership = create_membership(
        status="suspended",
    )

    now = membership.updated_at + timedelta(minutes=5)

    with pytest.raises(MembershipNotActiveError):
        membership.deactivate(now=now)
