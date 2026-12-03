from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.use_cases.validate_invitation_token import (
    ValidateInvitationToken,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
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
# FAKE TOKEN MANAGER
# ============================================================


class FakeTokenManager:
    def __init__(self, result="hashed-token"):

        self.result = result
        self.received_tokens = []

    def hash_token(self, raw_token):

        self.received_tokens.append(raw_token)

        return self.result


# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================


class FakeInvitationRepository:
    def __init__(self, invitation):

        self.invitation = invitation

        self.looked_up_hashes = []
        self.updated_invitations = []

    def get_by_token_hash(self, token_hash):

        self.looked_up_hashes.append(token_hash)

        if self.invitation is None:
            return None

        if self.invitation.token_hash != token_hash:
            return None

        return self.invitation

    def update(self, invitation):

        self.updated_invitations.append(invitation)


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(self, invitation):

        self.invitations = FakeInvitationRepository(invitation)

        self.commit_calls = 0

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_value, traceback):

        return False

    def commit(self):

        self.commit_calls += 1


# ============================================================
# TEST HELPERS
# ============================================================


def create_invitation(
    *,
    token_hash="hashed-token",
    status=InvitationStatus.PENDING,
    expires_at=None,
    created_at=None,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now

    expires_at = expires_at or (created_at + timedelta(days=7))

    return Invitation(
        id=uuid4(),
        organization_id=uuid4(),
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash=token_hash,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )


def create_setup(invitation):

    uow = FakeUnitOfWork(invitation)

    token_manager = FakeTokenManager()

    use_case = ValidateInvitationToken(
        unit_of_work_factory=lambda: uow,
        token_manager=token_manager,
    )

    return use_case, uow, token_manager


# ============================================================
# TEST 1: VALID INVITATION TOKEN
# ============================================================


def test_validate_invitation_token_success():

    invitation = create_invitation()

    use_case, uow, token_manager = create_setup(invitation)

    now = datetime.now(timezone.utc)

    result = use_case.execute(
        raw_token="raw-invitation-token",
        now=now,
    )

    assert result is invitation

    assert token_manager.received_tokens == ["raw-invitation-token"]

    assert uow.invitations.looked_up_hashes == [invitation.token_hash]

    assert uow.commit_calls == 0


# ============================================================
# TEST 2: UNKNOWN TOKEN IS REJECTED
# ============================================================


def test_validate_unknown_invitation_token():

    use_case, uow, _ = create_setup(None)

    with pytest.raises(InvalidInvitationTokenError):
        use_case.execute(
            raw_token="unknown-token",
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 3: ACCEPTED INVITATION IS REJECTED
# ============================================================


def test_validate_accepted_invitation():

    invitation = create_invitation(
        status=InvitationStatus.ACCEPTED,
    )

    use_case, uow, _ = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="raw-invitation-token",
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 4: REVOKED INVITATION IS REJECTED
# ============================================================


def test_validate_revoked_invitation():

    invitation = create_invitation(
        status=InvitationStatus.REVOKED,
    )

    use_case, uow, _ = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="raw-invitation-token",
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 5: EXPIRED STATUS IS REJECTED
# ============================================================


def test_validate_expired_status_invitation():

    invitation = create_invitation(
        status=InvitationStatus.EXPIRED,
    )

    use_case, uow, _ = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="raw-invitation-token",
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 6: PENDING INVITATION PAST EXPIRATION
# ============================================================


def test_validate_expired_pending_invitation():

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation = create_invitation(
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case, uow, _ = create_setup(invitation)

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            raw_token="raw-invitation-token",
            now=now,
        )

    assert invitation.status == InvitationStatus.EXPIRED

    assert invitation.expired_at == now

    assert invitation.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]

    assert uow.commit_calls == 1


# ============================================================
# TEST 7: TOKEN HASH IS USED FOR REPOSITORY LOOKUP
# ============================================================


def test_token_is_hashed_before_repository_lookup():

    invitation = create_invitation()

    use_case, uow, token_manager = create_setup(invitation)

    use_case.execute(
        raw_token="raw-secret-token",
        now=datetime.now(timezone.utc),
    )

    assert token_manager.received_tokens == ["raw-secret-token"]

    assert uow.invitations.looked_up_hashes == ["hashed-token"]


# ============================================================
# TEST 8: EXPIRED INVITATION IS COMMITTED BEFORE ERROR
# ============================================================


def test_expired_invitation_is_committed():

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation = create_invitation(
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case, uow, _ = create_setup(invitation)

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            raw_token="raw-invitation-token",
            now=now,
        )

    assert uow.commit_calls == 1


# ============================================================
# TEST 9: VALID INVITATION IS NOT MODIFIED
# ============================================================


def test_valid_invitation_is_not_modified():

    invitation = create_invitation()

    use_case, uow, _ = create_setup(invitation)

    result = use_case.execute(
        raw_token="raw-invitation-token",
        now=datetime.now(timezone.utc),
    )

    assert result.status == InvitationStatus.PENDING

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0
