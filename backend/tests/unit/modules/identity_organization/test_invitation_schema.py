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
from app.modules.identity_organization.presentation.api.schemas.invitation_schema import (
    CreateInvitationRequest,
    InvitationResponse,
)

# ============================================================
# TEST 1: VALID INVITATION REQUEST
# ============================================================


def test_create_invitation_request_valid():

    request = CreateInvitationRequest(
        invited_email="sarah@example.com",
        assigned_role="editor",
    )

    assert request.invited_email == "sarah@example.com"

    assert request.assigned_role == MembershipRole.EDITOR


# ============================================================
# TEST 2: EMAIL IS NORMALIZED
# ============================================================


def test_create_invitation_request_normalizes_email():

    request = CreateInvitationRequest(
        invited_email="  Sarah@Example.COM  ",
        assigned_role="editor",
    )

    assert request.invited_email == "sarah@example.com"


# ============================================================
# TEST 3: INVALID EMAIL IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "email",
    [
        "invalid-email",
        "sarah@",
        "@example.com",
        "sarah example@example.com",
        "",
        "   ",
    ],
)
def test_create_invitation_request_invalid_email(email):

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email=email,
            assigned_role="editor",
        )


# ============================================================
# TEST 4: EMAIL EXCEEDING MAXIMUM LENGTH IS REJECTED
# ============================================================


def test_create_invitation_request_email_too_long():

    email = "a" * 244 + "@example.com"

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email=email,
            assigned_role="editor",
        )


# ============================================================
# TEST 5: MISSING EMAIL IS REJECTED
# ============================================================


def test_create_invitation_request_missing_email():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            assigned_role="editor",
        )


# ============================================================
# TEST 6: MISSING ROLE IS REJECTED
# ============================================================


def test_create_invitation_request_missing_role():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
        )


# ============================================================
# TEST 7: ALL FIVE APPROVED ROLES ARE ACCEPTED
# ============================================================


@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_create_invitation_request_approved_roles(role):

    request = CreateInvitationRequest(
        invited_email="sarah@example.com",
        assigned_role=role,
    )

    assert request.assigned_role == role


# ============================================================
# TEST 8: UNSUPPORTED ROLE IS REJECTED
# ============================================================


def test_create_invitation_request_unsupported_role():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
            assigned_role="super_admin",
        )


# ============================================================
# TEST 9: CLIENT CANNOT PROVIDE ORGANIZATION ID
# ============================================================


def test_create_invitation_request_rejects_organization_id():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
            assigned_role="editor",
            organization_id=str(uuid4()),
        )


# ============================================================
# TEST 10: CLIENT CANNOT PROVIDE INVITER MEMBERSHIP ID
# ============================================================


def test_create_invitation_request_rejects_inviter_membership_id():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
            assigned_role="editor",
            invited_by_membership_id=str(uuid4()),
        )


# ============================================================
# TEST 11: CLIENT CANNOT PROVIDE TOKEN HASH
# ============================================================


def test_create_invitation_request_rejects_token_hash():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
            assigned_role="editor",
            token_hash="a" * 64,
        )


# ============================================================
# TEST 12: CLIENT CANNOT PROVIDE INVITATION STATUS
# ============================================================


def test_create_invitation_request_rejects_status():

    with pytest.raises(ValidationError):
        CreateInvitationRequest(
            invited_email="sarah@example.com",
            assigned_role="editor",
            status="accepted",
        )


# ============================================================
# TEST 13: VALID INVITATION RESPONSE
# ============================================================


def test_invitation_response_valid():

    invitation_id = uuid4()
    organization_id = uuid4()
    expires_at = datetime.now(timezone.utc)

    response = InvitationResponse(
        id=invitation_id,
        invited_email="sarah@example.com",
        organization_id=organization_id,
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        expires_at=expires_at,
    )

    assert response.id == invitation_id

    assert response.invited_email == "sarah@example.com"

    assert response.organization_id == organization_id

    assert response.assigned_role == MembershipRole.EDITOR

    assert response.status == InvitationStatus.PENDING

    assert response.expires_at == expires_at


# ============================================================
# TEST 14: RESPONSE UUID SERIALIZATION
# ============================================================


def test_invitation_response_uuid_serialization():

    invitation_id = uuid4()
    organization_id = uuid4()

    response = InvitationResponse(
        id=invitation_id,
        invited_email="sarah@example.com",
        organization_id=organization_id,
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        expires_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["id"] == str(invitation_id)

    assert serialized["organization_id"] == str(organization_id)


# ============================================================
# TEST 15: RESPONSE ROLE AND STATUS SERIALIZATION
# ============================================================


def test_invitation_response_enum_serialization():

    response = InvitationResponse(
        id=uuid4(),
        invited_email="sarah@example.com",
        organization_id=uuid4(),
        assigned_role=MembershipRole.OWNER,
        status=InvitationStatus.PENDING,
        expires_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["assigned_role"] == "owner"

    assert serialized["status"] == "pending"


# ============================================================
# TEST 16: RESPONSE DOES NOT EXPOSE RAW TOKEN
# ============================================================


def test_invitation_response_does_not_expose_token():

    response = InvitationResponse(
        id=uuid4(),
        invited_email="sarah@example.com",
        organization_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        expires_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump()

    assert "token" not in serialized

    assert "raw_token" not in serialized

    assert "token_hash" not in serialized


# ============================================================
# TEST 17: RESPONSE REJECTS UNEXPECTED FIELDS
# ============================================================


def test_invitation_response_rejects_token_field():

    with pytest.raises(ValidationError):
        InvitationResponse(
            id=uuid4(),
            invited_email="sarah@example.com",
            organization_id=uuid4(),
            assigned_role=MembershipRole.EDITOR,
            status=InvitationStatus.PENDING,
            expires_at=datetime.now(timezone.utc),
            raw_token="secret-token",
        )
