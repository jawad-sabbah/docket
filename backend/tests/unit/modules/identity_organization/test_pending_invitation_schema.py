from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.schemas.pending_invitation_schema import (
    InvitationInviterResponse,
    PendingInvitationResponse,
)

# ============================================================
# TEST 1: VALID PENDING INVITATION RESPONSE
# ============================================================


def test_pending_invitation_response_valid():

    invitation_id = uuid4()
    user_id = uuid4()
    now = datetime.now(timezone.utc)

    inviter = InvitationInviterResponse(
        user_id=user_id,
        full_name="Ahmad Nasr",
        email="ahmad@example.com",
    )

    response = PendingInvitationResponse(
        invitation_id=invitation_id,
        invited_email="sarah@example.com",
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        invited_by=inviter,
        created_at=now,
        expires_at=now,
    )

    assert response.invitation_id == invitation_id
    assert response.invited_email == "sarah@example.com"
    assert response.assigned_role == MembershipRole.EDITOR
    assert response.status == InvitationStatus.PENDING
    assert response.invited_by.user_id == user_id
    assert response.invited_by.full_name == "Ahmad Nasr"
    assert response.created_at == now


# ============================================================
# TEST 2: INVITER INFORMATION CAN BE NULL
# ============================================================


def test_pending_invitation_response_without_inviter():

    response = PendingInvitationResponse(
        invitation_id=uuid4(),
        invited_email="sarah@example.com",
        assigned_role=MembershipRole.VIEWER,
        status=InvitationStatus.PENDING,
        invited_by=None,
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc),
    )

    assert response.invited_by is None


# ============================================================
# TEST 3: INVITER NAME CAN BE NULL
# ============================================================


def test_invitation_inviter_response_without_name():

    inviter = InvitationInviterResponse(
        user_id=uuid4(),
        full_name=None,
        email="ahmad@example.com",
    )

    assert inviter.full_name is None


# ============================================================
# TEST 4: INVALID ASSIGNED ROLE IS REJECTED
# ============================================================


def test_pending_invitation_response_invalid_role():

    with pytest.raises(ValidationError):
        PendingInvitationResponse(
            invitation_id=uuid4(),
            invited_email="sarah@example.com",
            assigned_role="super_admin",
            status=InvitationStatus.PENDING,
            invited_by=None,
            created_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 5: INVALID INVITATION STATUS IS REJECTED
# ============================================================


def test_pending_invitation_response_invalid_status():

    with pytest.raises(ValidationError):
        PendingInvitationResponse(
            invitation_id=uuid4(),
            invited_email="sarah@example.com",
            assigned_role=MembershipRole.EDITOR,
            status="invalid_status",
            invited_by=None,
            created_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 6: UUID SERIALIZATION
# ============================================================


def test_pending_invitation_response_uuid_serialization():

    invitation_id = uuid4()
    user_id = uuid4()

    response = PendingInvitationResponse(
        invitation_id=invitation_id,
        invited_email="sarah@example.com",
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        invited_by=InvitationInviterResponse(
            user_id=user_id,
            full_name="Ahmad Nasr",
            email="ahmad@example.com",
        ),
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["invitation_id"] == str(invitation_id)

    assert serialized["invited_by"]["user_id"] == str(user_id)


# ============================================================
# TEST 7: ENUM SERIALIZATION
# ============================================================


def test_pending_invitation_response_enum_serialization():

    response = PendingInvitationResponse(
        invitation_id=uuid4(),
        invited_email="sarah@example.com",
        assigned_role=MembershipRole.CONTRIBUTOR,
        status=InvitationStatus.PENDING,
        invited_by=None,
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["assigned_role"] == "contributor"

    assert serialized["status"] == "pending"


# ============================================================
# TEST 8: SENSITIVE INVITATION FIELDS ARE NOT EXPOSED
# ============================================================


def test_pending_invitation_response_excludes_sensitive_fields():

    expected_fields = {
        "invitation_id",
        "invited_email",
        "assigned_role",
        "status",
        "invited_by",
        "created_at",
        "expires_at",
    }

    actual_fields = set(PendingInvitationResponse.model_fields.keys())

    assert actual_fields == expected_fields

    assert "token" not in actual_fields
    assert "raw_token" not in actual_fields
    assert "token_hash" not in actual_fields


# ============================================================
# TEST 9: INVITER RESPONSE EXCLUDES SENSITIVE FIELDS
# ============================================================


def test_invitation_inviter_response_excludes_sensitive_fields():

    expected_fields = {
        "user_id",
        "full_name",
        "email",
    }

    actual_fields = set(InvitationInviterResponse.model_fields.keys())

    assert actual_fields == expected_fields

    assert "password_hash" not in actual_fields
    assert "access_token" not in actual_fields
    assert "refresh_token" not in actual_fields
