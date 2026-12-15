from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.schemas.organization_member_schema import (
    OrganizationMemberResponse,
)

# ============================================================
# TEST 1: VALID ORGANIZATION MEMBER RESPONSE
# ============================================================


def test_organization_member_response_valid():

    membership_id = uuid4()
    user_id = uuid4()
    now = datetime.now(timezone.utc)

    response = OrganizationMemberResponse(
        membership_id=membership_id,
        user_id=user_id,
        full_name="Sarah Haddad",
        email="sarah@example.com",
        role=MembershipRole.EDITOR,
        status="active",
        joined_at=now,
    )

    assert response.membership_id == membership_id
    assert response.user_id == user_id
    assert response.full_name == "Sarah Haddad"
    assert response.email == "sarah@example.com"
    assert response.role == MembershipRole.EDITOR
    assert response.status == "active"
    assert response.joined_at == now


# ============================================================
# TEST 2: MEMBER NAME CAN BE NULL
# ============================================================


def test_organization_member_response_without_name():

    response = OrganizationMemberResponse(
        membership_id=uuid4(),
        user_id=uuid4(),
        full_name=None,
        email="sarah@example.com",
        role=MembershipRole.VIEWER,
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    assert response.full_name is None


# ============================================================
# TEST 3: INVALID ROLE IS REJECTED
# ============================================================


def test_organization_member_response_invalid_role():

    with pytest.raises(ValidationError):
        OrganizationMemberResponse(
            membership_id=uuid4(),
            user_id=uuid4(),
            full_name="Sarah Haddad",
            email="sarah@example.com",
            role="super_admin",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 4: REQUIRED FIELDS CANNOT BE OMITTED
# ============================================================


def test_organization_member_response_missing_fields():

    with pytest.raises(ValidationError):
        OrganizationMemberResponse(
            membership_id=uuid4(),
            user_id=uuid4(),
            email="sarah@example.com",
        )


# ============================================================
# TEST 5: UUID SERIALIZATION
# ============================================================


def test_organization_member_response_uuid_serialization():

    membership_id = uuid4()
    user_id = uuid4()

    response = OrganizationMemberResponse(
        membership_id=membership_id,
        user_id=user_id,
        full_name="Sarah Haddad",
        email="sarah@example.com",
        role=MembershipRole.EDITOR,
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["membership_id"] == str(membership_id)
    assert serialized["user_id"] == str(user_id)


# ============================================================
# TEST 6: ROLE SERIALIZATION
# ============================================================


def test_organization_member_response_role_serialization():

    response = OrganizationMemberResponse(
        membership_id=uuid4(),
        user_id=uuid4(),
        full_name="Sarah Haddad",
        email="sarah@example.com",
        role=MembershipRole.CONTRIBUTOR,
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["role"] == "contributor"


# ============================================================
# TEST 7: SENSITIVE FIELDS ARE NOT EXPOSED
# ============================================================


def test_organization_member_response_excludes_sensitive_fields():

    expected_fields = {
        "membership_id",
        "user_id",
        "full_name",
        "email",
        "role",
        "status",
        "joined_at",
    }

    actual_fields = set(OrganizationMemberResponse.model_fields.keys())

    assert actual_fields == expected_fields

    assert "password_hash" not in actual_fields
    assert "access_token" not in actual_fields
    assert "refresh_token" not in actual_fields
