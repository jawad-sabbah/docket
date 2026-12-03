from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)

from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationExpirationError,
    InvalidInvitationRoleError,
    InvalidInvitationStatusError,
    InvalidInvitationTokenHashError,
    InvitationExpiredError,
    InvitationNotExpiredError,
    InvitationNotPendingError,
)

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)

from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


# ============================================================
# TEST HELPER
# ============================================================

def create_invitation(**overrides):

    now = datetime.now(timezone.utc)

    data = {
        "id": uuid4(),
        "organization_id": uuid4(),
        "invited_email": EmailAddress("Sarah@Example.com"),
        "invited_by_membership_id": uuid4(),
        "assigned_role": MembershipRole.EDITOR,
        "token_hash": "a" * 64,
        "status": InvitationStatus.PENDING,
        "expires_at": now + timedelta(days=7),
        "created_at": now,
        "updated_at": now,
    }

    data.update(overrides)

    return Invitation(**data)


# ============================================================
# TEST 1: CREATE INVITATION
# ============================================================

def test_create_invitation():

    invitation = create_invitation()

    assert invitation.id is not None
    assert invitation.organization_id is not None
    assert invitation.invited_email.value == "sarah@example.com"
    assert invitation.invited_by_membership_id is not None
    assert invitation.assigned_role == MembershipRole.EDITOR
    assert invitation.token_hash == "a" * 64
    assert invitation.status == InvitationStatus.PENDING

    assert invitation.accepted_at is None
    assert invitation.revoked_at is None
    assert invitation.expired_at is None

    assert invitation.created_at is not None
    assert invitation.updated_at is not None


# ============================================================
# TEST 2: STRING ROLE CONVERSION
# ============================================================

def test_invitation_converts_string_role():

    invitation = create_invitation(assigned_role="viewer")

    assert invitation.assigned_role == MembershipRole.VIEWER


# ============================================================
# TEST 3: INVALID ROLE
# ============================================================

def test_invitation_rejects_invalid_role():

    with pytest.raises(InvalidInvitationRoleError):
        create_invitation(assigned_role="super_admin")


# ============================================================
# TEST 4: STRING STATUS CONVERSION
# ============================================================

def test_invitation_converts_string_status():

    invitation = create_invitation(status="pending")

    assert invitation.status == InvitationStatus.PENDING


# ============================================================
# TEST 5: INVALID STATUS
# ============================================================

def test_invitation_rejects_invalid_status():

    with pytest.raises(InvalidInvitationStatusError):
        create_invitation(status="deleted")


# ============================================================
# TEST 6: EMPTY TOKEN HASH
# ============================================================

@pytest.mark.parametrize(
    "token_hash",
    ["", "   ", None],
)
def test_invitation_rejects_empty_token_hash(token_hash):

    with pytest.raises(InvalidInvitationTokenHashError):
        create_invitation(token_hash=token_hash)


# ============================================================
# TEST 7: INVALID EXPIRATION
# ============================================================

def test_invitation_expiration_must_be_after_creation():

    now = datetime.now(timezone.utc)

    with pytest.raises(InvalidInvitationExpirationError):
        create_invitation(
            created_at=now,
            expires_at=now,
        )


# ============================================================
# TEST 8: VALID BEFORE EXPIRATION
# ============================================================

def test_invitation_is_valid_before_expiration():

    invitation = create_invitation()

    assert invitation.is_valid_at(
        datetime.now(timezone.utc)
    ) is True


# ============================================================
# TEST 9: INVALID AT EXPIRATION
# ============================================================

def test_invitation_is_invalid_at_expiration():

    invitation = create_invitation()

    assert invitation.is_valid_at(
        invitation.expires_at
    ) is False


# ============================================================
# TEST 10: ACCEPT INVITATION
# ============================================================

def test_accept_invitation():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    invitation.accept(now)

    assert invitation.status == InvitationStatus.ACCEPTED
    assert invitation.accepted_at == now
    assert invitation.updated_at == now


# ============================================================
# TEST 11: CANNOT ACCEPT TWICE
# ============================================================

def test_cannot_accept_invitation_twice():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    invitation.accept(now)

    with pytest.raises(InvitationNotPendingError):
        invitation.accept(now)


# ============================================================
# TEST 12: CANNOT ACCEPT EXPIRED INVITATION
# ============================================================

def test_cannot_accept_expired_invitation():

    invitation = create_invitation()

    with pytest.raises(InvitationExpiredError):
        invitation.accept(invitation.expires_at)


# ============================================================
# TEST 13: REVOKE INVITATION
# ============================================================

def test_revoke_invitation():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    invitation.revoke(now)

    assert invitation.status == InvitationStatus.REVOKED
    assert invitation.revoked_at == now
    assert invitation.updated_at == now


# ============================================================
# TEST 14: CANNOT ACCEPT REVOKED INVITATION
# ============================================================

def test_cannot_accept_revoked_invitation():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    invitation.revoke(now)

    with pytest.raises(InvitationNotPendingError):
        invitation.accept(now)


# ============================================================
# TEST 15: EXPIRE INVITATION
# ============================================================

def test_expire_invitation():

    invitation = create_invitation()

    now = invitation.expires_at

    invitation.expire(now)

    assert invitation.status == InvitationStatus.EXPIRED
    assert invitation.expired_at == now
    assert invitation.updated_at == now


# ============================================================
# TEST 16: CANNOT EXPIRE EARLY
# ============================================================

def test_cannot_expire_invitation_early():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    with pytest.raises(InvitationNotExpiredError):
        invitation.expire(now)


# ============================================================
# TEST 17: EXPIRED STATUS CANNOT BE ACCEPTED
# ============================================================

def test_cannot_accept_expired_status_invitation():

    invitation = create_invitation()

    invitation.expire(invitation.expires_at)

    with pytest.raises(InvitationNotPendingError):
        invitation.accept(
            invitation.expires_at + timedelta(seconds=1)
        )


# ============================================================
# TEST 18: ACCEPTED INVITATION CANNOT BE REVOKED
# ============================================================

def test_cannot_revoke_accepted_invitation():

    invitation = create_invitation()

    now = datetime.now(timezone.utc)

    invitation.accept(now)

    with pytest.raises(InvitationNotPendingError):
        invitation.revoke(now)


# ============================================================
# TEST 19: REVOKED INVITATION CANNOT BE EXPIRED
# ============================================================

def test_cannot_expire_revoked_invitation():

    invitation = create_invitation()

    invitation.revoke(datetime.now(timezone.utc))

    with pytest.raises(InvitationNotPendingError):
        invitation.expire(invitation.expires_at)


# ============================================================
# TEST 20: EMAIL ADDRESS VALUE OBJECT REQUIRED
# ============================================================

def test_invitation_requires_email_address():

    with pytest.raises(TypeError):
        create_invitation(
            invited_email="sarah@example.com",
        )


# ============================================================
# TEST 21: ALL INVITATION STATES
# ============================================================

def test_invitation_status_values():

    assert InvitationStatus.PENDING.value == "pending"
    assert InvitationStatus.ACCEPTED.value == "accepted"
    assert InvitationStatus.REVOKED.value == "revoked"
    assert InvitationStatus.EXPIRED.value == "expired"


# ============================================================
# TEST 22: UPDATED AT CHANGES WHEN ACCEPTED
# ============================================================

def test_updated_at_changes_when_accepted():

    invitation = create_invitation()

    now = invitation.created_at + timedelta(minutes=5)

    invitation.accept(now)

    assert invitation.updated_at == now


# ============================================================
# TEST 23: UPDATED AT CHANGES WHEN REVOKED
# ============================================================

def test_updated_at_changes_when_revoked():

    invitation = create_invitation()

    now = invitation.created_at + timedelta(minutes=5)

    invitation.revoke(now)

    assert invitation.updated_at == now


# ============================================================
# TEST 24: UPDATED AT CHANGES WHEN EXPIRED
# ============================================================

def test_updated_at_changes_when_expired():

    invitation = create_invitation()

    now = invitation.expires_at

    invitation.expire(now)

    assert invitation.updated_at == now
