from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.schemas.membership_management_schema import (
    RemoveOrganizationMemberResponse,
    UpdateMemberRoleRequest,
    UpdateMemberRoleResponse,
)

# ============================================================
# TEST 1: VALID ROLE UPDATE REQUEST
# ============================================================


def test_update_member_role_request_valid():

    request = UpdateMemberRoleRequest(
        new_role="editor",
    )

    assert request.new_role == MembershipRole.EDITOR


# ============================================================
# TEST 2: ALL ASSIGNABLE ROLES ARE ACCEPTED
# ============================================================


@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_update_member_role_request_approved_roles(role):

    request = UpdateMemberRoleRequest(
        new_role=role,
    )

    assert request.new_role == role


# ============================================================
# TEST 3: OWNER CANNOT BE ASSIGNED
# ============================================================


def test_update_member_role_request_rejects_owner():

    with pytest.raises(
        ValidationError,
        match="OWNER role cannot be assigned",
    ):
        UpdateMemberRoleRequest(
            new_role=MembershipRole.OWNER,
        )


# ============================================================
# TEST 4: UNSUPPORTED ROLE IS REJECTED
# ============================================================


def test_update_member_role_request_unsupported_role():

    with pytest.raises(ValidationError):
        UpdateMemberRoleRequest(
            new_role="super_admin",
        )


# ============================================================
# TEST 5: MISSING ROLE IS REJECTED
# ============================================================


def test_update_member_role_request_missing_role():

    with pytest.raises(ValidationError):
        UpdateMemberRoleRequest()


# ============================================================
# TEST 6: CLIENT CANNOT PROVIDE ORGANIZATION ID
# ============================================================


def test_update_member_role_request_rejects_organization_id():

    with pytest.raises(ValidationError):
        UpdateMemberRoleRequest(
            new_role="editor",
            organization_id=str(uuid4()),
        )


# ============================================================
# TEST 7: CLIENT CANNOT PROVIDE ACTING USER ID
# ============================================================


def test_update_member_role_request_rejects_acting_user_id():

    with pytest.raises(ValidationError):
        UpdateMemberRoleRequest(
            new_role="editor",
            acting_user_id=str(uuid4()),
        )


# ============================================================
# TEST 8: CLIENT CANNOT PROVIDE MEMBERSHIP ID
# ============================================================


def test_update_member_role_request_rejects_membership_id():

    with pytest.raises(ValidationError):
        UpdateMemberRoleRequest(
            new_role="editor",
            membership_id=str(uuid4()),
        )


# ============================================================
# TEST 9: VALID ROLE UPDATE RESPONSE
# ============================================================


def test_update_member_role_response_valid():

    acting_user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()

    modified_at = datetime.now(timezone.utc)

    response = UpdateMemberRoleResponse(
        acting_user_id=acting_user_id,
        organization_id=organization_id,
        membership_id=membership_id,
        previous_role=MembershipRole.EDITOR,
        new_role=MembershipRole.ADMINISTRATOR,
        modified_at=modified_at,
    )

    assert response.acting_user_id == acting_user_id

    assert response.organization_id == organization_id

    assert response.membership_id == membership_id

    assert response.previous_role == MembershipRole.EDITOR

    assert response.new_role == MembershipRole.ADMINISTRATOR

    assert response.modified_at == modified_at


# ============================================================
# TEST 10: ROLE UPDATE RESPONSE SERIALIZATION
# ============================================================


def test_update_member_role_response_serialization():

    response = UpdateMemberRoleResponse(
        acting_user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        previous_role=MembershipRole.EDITOR,
        new_role=MembershipRole.CONTRIBUTOR,
        modified_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["previous_role"] == "editor"

    assert serialized["new_role"] == "contributor"

    assert isinstance(
        serialized["acting_user_id"],
        str,
    )


# ============================================================
# TEST 11: ROLE UPDATE RESPONSE EXCLUDES SENSITIVE FIELDS
# ============================================================


def test_update_member_role_response_excludes_sensitive_fields():

    expected_fields = {
        "acting_user_id",
        "organization_id",
        "membership_id",
        "previous_role",
        "new_role",
        "modified_at",
    }

    actual_fields = set(UpdateMemberRoleResponse.model_fields.keys())

    assert actual_fields == expected_fields

    assert "password_hash" not in actual_fields

    assert "access_token" not in actual_fields

    assert "refresh_token" not in actual_fields


# ============================================================
# TEST 12: VALID MEMBERSHIP REMOVAL RESPONSE
# ============================================================


def test_remove_organization_member_response_valid():

    acting_user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()

    removed_at = datetime.now(timezone.utc)

    response = RemoveOrganizationMemberResponse(
        acting_user_id=acting_user_id,
        organization_id=organization_id,
        membership_id=membership_id,
        previous_role=MembershipRole.EDITOR,
        previous_status="active",
        new_status="inactive",
        removed_at=removed_at,
    )

    assert response.acting_user_id == acting_user_id

    assert response.organization_id == organization_id

    assert response.membership_id == membership_id

    assert response.previous_role == MembershipRole.EDITOR

    assert response.previous_status == "active"

    assert response.new_status == "inactive"

    assert response.removed_at == removed_at


# ============================================================
# TEST 13: REMOVAL RESPONSE REQUIRES ACTIVE PREVIOUS STATUS
# ============================================================


def test_remove_member_response_rejects_invalid_previous_status():

    with pytest.raises(ValidationError):
        RemoveOrganizationMemberResponse(
            acting_user_id=uuid4(),
            organization_id=uuid4(),
            membership_id=uuid4(),
            previous_role=MembershipRole.EDITOR,
            previous_status="inactive",
            new_status="inactive",
            removed_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 14: REMOVAL RESPONSE REQUIRES INACTIVE NEW STATUS
# ============================================================


def test_remove_member_response_rejects_invalid_new_status():

    with pytest.raises(ValidationError):
        RemoveOrganizationMemberResponse(
            acting_user_id=uuid4(),
            organization_id=uuid4(),
            membership_id=uuid4(),
            previous_role=MembershipRole.EDITOR,
            previous_status="active",
            new_status="active",
            removed_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 15: REMOVAL RESPONSE SERIALIZATION
# ============================================================


def test_remove_member_response_serialization():

    response = RemoveOrganizationMemberResponse(
        acting_user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        previous_role=MembershipRole.CONTRIBUTOR,
        previous_status="active",
        new_status="inactive",
        removed_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["previous_role"] == "contributor"

    assert serialized["previous_status"] == "active"

    assert serialized["new_status"] == "inactive"


# ============================================================
# TEST 16: REMOVAL RESPONSE EXCLUDES SENSITIVE FIELDS
# ============================================================


def test_remove_member_response_excludes_sensitive_fields():

    expected_fields = {
        "acting_user_id",
        "organization_id",
        "membership_id",
        "previous_role",
        "previous_status",
        "new_status",
        "removed_at",
    }

    actual_fields = set(RemoveOrganizationMemberResponse.model_fields.keys())

    assert actual_fields == expected_fields

    assert "password_hash" not in actual_fields

    assert "access_token" not in actual_fields

    assert "refresh_token" not in actual_fields
