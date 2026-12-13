from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    InvitationPermissionDeniedError,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.revoke_invitation import (
    RevokeInvitation,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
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
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)

# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================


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
    organization_id=None,
    status=InvitationStatus.PENDING,
    expires_at=None,
    created_at=None,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now - timedelta(days=1)

    expires_at = expires_at or (created_at + timedelta(days=7))

    return Invitation(
        id=uuid4(),
        organization_id=organization_id or uuid4(),
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash="a" * 64,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )


def create_context(
    organization_id=None,
    role=MembershipRole.OWNER,
):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=organization_id or uuid4(),
        membership_id=uuid4(),
        role=role,
    )


def create_setup(invitation):

    uow = FakeUnitOfWork(invitation)

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    use_case = RevokeInvitation(
        unit_of_work_factory=lambda: uow,
        permission_checker=permission_checker,
    )

    return use_case, uow


# ============================================================
# TEST 1: REVOKE INVITATION SUCCESSFULLY
# ============================================================


def test_revoke_invitation():

    invitation = create_invitation()

    context = create_context(invitation.organization_id)

    use_case, uow = create_setup(invitation)

    now = datetime.now(timezone.utc)

    result = use_case.execute(
        invitation_id=invitation.id,
        context=context,
        now=now,
    )

    assert result.status == InvitationStatus.REVOKED

    assert result.revoked_at == now

    assert result.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]

    assert uow.commit_calls == 1


# ============================================================
# TEST 2: INVITATION NOT FOUND
# ============================================================


def test_revoke_invitation_not_found():

    context = create_context()

    use_case, uow = create_setup(None)

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=uuid4(),
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 3: OTHER ORGANIZATION INVITATION IS NOT ACCESSIBLE
# ============================================================


def test_revoke_invitation_from_another_organization():

    invitation = create_invitation()

    context = create_context(uuid4())

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 4: EXPIRED INVITATION IS MARKED EXPIRED
# ============================================================


def test_revoke_expired_invitation_marks_it_expired():

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation = create_invitation(
        expires_at=expires_at,
        created_at=expires_at - timedelta(days=7),
    )

    context = create_context(invitation.organization_id)

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=now,
        )

    assert invitation.status == InvitationStatus.EXPIRED

    assert invitation.expired_at == now

    assert invitation.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]

    assert uow.commit_calls == 1


# ============================================================
# TEST 5: ACCEPTED INVITATION CANNOT BE REVOKED
# ============================================================


def test_revoke_accepted_invitation():

    invitation = create_invitation(
        status=InvitationStatus.ACCEPTED,
    )

    context = create_context(invitation.organization_id)

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 6: ALREADY REVOKED INVITATION CANNOT BE REVOKED AGAIN
# ============================================================


def test_revoke_already_revoked_invitation():

    invitation = create_invitation(
        status=InvitationStatus.REVOKED,
    )

    context = create_context(invitation.organization_id)

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 7: ONLY OWNER CAN REVOKE INVITATIONS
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
def test_non_owner_cannot_revoke_invitation(role):

    invitation = create_invitation()

    context = create_context(
        invitation.organization_id,
        role,
    )

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvitationPermissionDeniedError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.lookup_arguments == []

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 8: INVALID ORGANIZATION CONTEXT
# ============================================================


def test_revoke_invitation_invalid_context():

    invitation = create_invitation()

    use_case, uow = create_setup(invitation)

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            invitation_id=invitation.id,
            context=None,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0
