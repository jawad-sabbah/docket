import pytest

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


# TEST 1: All five roles are defined
def test_membership_roles():

    assert MembershipRole.OWNER.value == "owner"
    assert MembershipRole.ADMINISTRATOR.value == "administrator"
    assert MembershipRole.EDITOR.value == "editor"
    assert MembershipRole.CONTRIBUTOR.value == "contributor"
    assert MembershipRole.VIEWER.value == "viewer"


# TEST 2: Valid role conversion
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
def test_membership_role_from_string(role):

    result = MembershipRole(role)

    assert isinstance(result, MembershipRole)
    assert result.value == role


# TEST 3: Invalid role rejected
@pytest.mark.parametrize(
    "role",
    [
        "super_admin",
        "manager",
        "employee",
        "",
    ],
)
def test_invalid_membership_role(role):

    with pytest.raises(ValueError):
        MembershipRole(role)


# TEST 4: MembershipRole is a string enum
def test_membership_role_is_string_enum():

    assert isinstance(MembershipRole.OWNER, str)

    assert MembershipRole.OWNER == "owner"
