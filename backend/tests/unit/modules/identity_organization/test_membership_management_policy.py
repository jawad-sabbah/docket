import pytest

from app.modules.identity_organization.domain.exceptions import (
    LastActiveOrganizationOwnerError,
    OrganizationOwnerModificationNotAllowedError,
)
from app.modules.identity_organization.domain.services.membership_management_policy import (
    MembershipManagementPolicy,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)

# ============================================================
# TEST 1: ADMINISTRATOR CANNOT MODIFY OWNER MEMBERSHIP
# ============================================================


def test_administrator_cannot_modify_owner_membership():

    with pytest.raises(
        OrganizationOwnerModificationNotAllowedError,
    ):
        MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
            actor_role=MembershipRole.ADMINISTRATOR,
            target_role=MembershipRole.OWNER,
            active_owner_count=2,
        )


# ============================================================
# TEST 2: LAST ACTIVE OWNER CANNOT BE MODIFIED
# ============================================================


def test_last_active_owner_cannot_be_modified():

    with pytest.raises(
        LastActiveOrganizationOwnerError,
    ):
        MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
            actor_role=MembershipRole.OWNER,
            target_role=MembershipRole.OWNER,
            active_owner_count=1,
        )


# ============================================================
# TEST 3: OWNER CAN MODIFY ANOTHER OWNER IF ONE REMAINS
# ============================================================


def test_owner_can_modify_another_owner_if_one_remains():

    MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
        actor_role=MembershipRole.OWNER,
        target_role=MembershipRole.OWNER,
        active_owner_count=2,
    )


# ============================================================
# TEST 4: OWNER CAN MODIFY OWNER WHEN MULTIPLE OWNERS REMAIN
# ============================================================


@pytest.mark.parametrize(
    "active_owner_count",
    [2, 3, 5],
)
def test_owner_modification_with_multiple_active_owners(
    active_owner_count,
):

    MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
        actor_role=MembershipRole.OWNER,
        target_role=MembershipRole.OWNER,
        active_owner_count=active_owner_count,
    )


# ============================================================
# TEST 5: NON-OWNER MEMBERS DO NOT REQUIRE OWNER PROTECTION
# ============================================================


@pytest.mark.parametrize(
    "target_role",
    [
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_non_owner_membership_does_not_trigger_owner_protection(
    target_role,
):

    MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
        actor_role=MembershipRole.ADMINISTRATOR,
        target_role=target_role,
        active_owner_count=1,
    )


# ============================================================
# TEST 6: OWNER CANNOT BE MODIFIED WHEN NO ACTIVE OWNER REMAINS
# ============================================================


def test_owner_modification_rejected_when_owner_count_is_zero():

    with pytest.raises(
        LastActiveOrganizationOwnerError,
    ):
        MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
            actor_role=MembershipRole.OWNER,
            target_role=MembershipRole.OWNER,
            active_owner_count=0,
        )
