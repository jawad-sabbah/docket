from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.schemas.accept_invitation_schema import (
    AcceptInvitationRequest,
    AcceptInvitationResponse,
)

# ============================================================
# TEST 1: VALID ACCEPTANCE REQUEST
# ============================================================


def test_accept_invitation_request_valid():

    request = AcceptInvitationRequest(
        token="raw-invitation-token",
    )

    assert request.token == "raw-invitation-token"

    assert "raw-invitation-token" not in repr(request)


# ============================================================
# TEST 2: EMPTY TOKEN REJECTED
# ============================================================


def test_accept_invitation_request_empty_token():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest(
            token="",
        )


# ============================================================
# TEST 3: MISSING TOKEN REJECTED
# ============================================================


def test_accept_invitation_request_missing_token():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest()


# ============================================================
# TEST 4: TOKEN EXCEEDS MAXIMUM LENGTH
# ============================================================


def test_accept_invitation_request_long_token():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest(
            token="a" * 513,
        )


# ============================================================
# TEST 5: MAXIMUM TOKEN LENGTH ACCEPTED
# ============================================================


def test_accept_invitation_request_maximum_token_length():

    request = AcceptInvitationRequest(
        token="a" * 512,
    )

    assert len(request.token) == 512


# ============================================================
# TEST 6: ORGANIZATION ID CANNOT BE PROVIDED
# ============================================================


def test_accept_invitation_request_rejects_organization_id():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest(
            token="raw-invitation-token",
            organization_id=str(uuid4()),
        )


# ============================================================
# TEST 7: ROLE CANNOT BE PROVIDED
# ============================================================


def test_accept_invitation_request_rejects_role():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest(
            token="raw-invitation-token",
            role="owner",
        )


# ============================================================
# TEST 8: EXTRA FIELDS ARE REJECTED
# ============================================================


def test_accept_invitation_request_rejects_extra_fields():

    with pytest.raises(ValidationError):
        AcceptInvitationRequest(
            token="raw-invitation-token",
            user_id=str(uuid4()),
            organization_id=str(uuid4()),
            role="editor",
        )


# ============================================================
# TEST 9: VALID ACCEPTANCE RESPONSE
# ============================================================


def test_accept_invitation_response_valid():

    membership_id = uuid4()

    organization_id = uuid4()

    now = datetime.now(timezone.utc)

    response = AcceptInvitationResponse(
        membership_id=membership_id,
        organization_id=organization_id,
        role=MembershipRole.EDITOR,
        status="active",
        accepted_at=now,
    )

    assert response.membership_id == membership_id

    assert response.organization_id == organization_id

    assert response.role == MembershipRole.EDITOR

    assert response.status == "active"

    assert response.accepted_at == now


# ============================================================
# TEST 10: RESPONSE ROLE SERIALIZATION
# ============================================================


def test_accept_invitation_response_role_serialization():

    response = AcceptInvitationResponse(
        membership_id=uuid4(),
        organization_id=uuid4(),
        role=MembershipRole.EDITOR,
        status="active",
        accepted_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["role"] == "editor"


# ============================================================
# TEST 11: RESPONSE UUID SERIALIZATION
# ============================================================


def test_accept_invitation_response_uuid_serialization():

    membership_id = uuid4()

    organization_id = uuid4()

    response = AcceptInvitationResponse(
        membership_id=membership_id,
        organization_id=organization_id,
        role=MembershipRole.VIEWER,
        status="active",
        accepted_at=datetime.now(timezone.utc),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["membership_id"] == str(membership_id)

    assert serialized["organization_id"] == str(organization_id)


# ============================================================
# TEST 12: INVALID RESPONSE ROLE REJECTED
# ============================================================


def test_accept_invitation_response_invalid_role():

    with pytest.raises(ValidationError):
        AcceptInvitationResponse(
            membership_id=uuid4(),
            organization_id=uuid4(),
            role="super_admin",
            status="active",
            accepted_at=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 13: RESPONSE TIMESTAMP SERIALIZATION
# ============================================================


def test_accept_invitation_response_timestamp_serialization():

    now = datetime.now(timezone.utc)

    response = AcceptInvitationResponse(
        membership_id=uuid4(),
        organization_id=uuid4(),
        role=MembershipRole.CONTRIBUTOR,
        status="active",
        accepted_at=now,
    )

    serialized = response.model_dump(mode="json")

    assert serialized["accepted_at"] == (now.isoformat().replace("+00:00", "Z"))
