from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.use_cases.expire_invitation import (
    ExpireInvitation,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationNotExpiredError,
    InvitationNotFoundError,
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


class FakeInvitationRepository:
    def __init__(self, invitation):

        self.invitation = invitation
        self.lookup_arguments = []
        self.updated_invitations = []

    def get_by_id_for_organization_for_update(
        self,
        invitation_id,
        organization_id,
    ):

        self.lookup_arguments.append((invitation_id, organization_id))

        if self.invitation is None:
            return None

        if self.invitation.id != invitation_id:
            return None

        if self.invitation.organization_id != organization_id:
            return None

        return self.invitation

    def update(self, invitation):

        self.updated_invitations.append(invitation)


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


def create_invitation(
    organization_id=None,
    status=InvitationStatus.PENDING,
    expires_at=None,
):

    now = datetime.now(timezone.utc)

    return Invitation(
        id=uuid4(),
        organization_id=organization_id or uuid4(),
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash="b" * 64,
        status=status,
        expires_at=expires_at or now - timedelta(days=1),
        created_at=now - timedelta(days=8),
        updated_at=now - timedelta(days=8),
    )


def create_setup(invitation):

    uow = FakeUnitOfWork(invitation)

    use_case = ExpireInvitation(
        unit_of_work_factory=lambda: uow,
    )

    return use_case, uow


# ============================================================
# TEST 1: EXPIRE PENDING INVITATION
# ============================================================


def test_expire_invitation():

    invitation = create_invitation()

    use_case, uow = create_setup(invitation)

    now = datetime.now(timezone.utc)

    result = use_case.execute(
        invitation_id=invitation.id,
        organization_id=invitation.organization_id,
        now=now,
    )

    assert result.status == InvitationStatus.EXPIRED
    assert result.expired_at == now
    assert result.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]
    assert uow.commit_calls == 1


# ============================================================
# TEST 2: INVITATION NOT FOUND
# ============================================================


def test_expire_invitation_not_found():

    use_case, uow = create_setup(None)

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=uuid4(),
            organization_id=uuid4(),
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 3: WRONG ORGANIZATION IS REJECTED
# ============================================================


def test_expire_invitation_from_another_organization():

    invitation = create_invitation()

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=invitation.id,
            organization_id=uuid4(),
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.updated_invitations == []
    assert uow.commit_calls == 0


# ============================================================
# TEST 4: CANNOT EXPIRE BEFORE EXPIRATION DATE
# ============================================================


def test_expire_invitation_too_early():

    now = datetime.now(timezone.utc)

    invitation = create_invitation(
        expires_at=now + timedelta(days=2),
    )

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotExpiredError):
        use_case.execute(
            invitation_id=invitation.id,
            organization_id=invitation.organization_id,
            now=now,
        )

    assert uow.invitations.updated_invitations == []
    assert uow.commit_calls == 0


# ============================================================
# TEST 5: ACCEPTED INVITATION CANNOT BE EXPIRED
# ============================================================


def test_expire_accepted_invitation():

    invitation = create_invitation(
        status=InvitationStatus.ACCEPTED,
    )

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            organization_id=invitation.organization_id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 6: REVOKED INVITATION CANNOT BE EXPIRED
# ============================================================


def test_expire_revoked_invitation():

    invitation = create_invitation(
        status=InvitationStatus.REVOKED,
    )

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            organization_id=invitation.organization_id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 7: ALREADY EXPIRED INVITATION IS IDEMPOTENT
# ============================================================


def test_expire_already_expired_invitation():

    invitation = create_invitation(
        status=InvitationStatus.EXPIRED,
    )

    original_expired_at = invitation.expires_at + timedelta(seconds=1)

    invitation.expired_at = original_expired_at

    use_case, uow = create_setup(invitation)

    result = use_case.execute(
        invitation_id=invitation.id,
        organization_id=invitation.organization_id,
        now=datetime.now(timezone.utc),
    )

    assert result is invitation

    assert result.expired_at == original_expired_at

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0
