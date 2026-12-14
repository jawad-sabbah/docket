from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.invitation_dto import (
    AcceptInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    InvalidAccessTokenError,
    InvitationEmailMismatchError,
    InvitationOrganizationUnavailableError,
)
from app.modules.identity_organization.application.use_cases.accept_invitation import (
    AcceptInvitation,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.entities.organization import (
    Organization,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
    MembershipNotInactiveError,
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
    def __init__(self):

        self.hashed_tokens = []

    def hash_token(self, raw_token):

        if not isinstance(raw_token, str) or not raw_token:
            raise InvalidInvitationTokenError("Invalid invitation token.")

        self.hashed_tokens.append(raw_token)

        return f"hashed:{raw_token}"


# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================


class FakeInvitationRepository:
    def __init__(self, invitation):

        self.invitation = invitation

        self.lookup_arguments = []

        self.updated_invitations = []

    def get_by_token_hash_for_update(self, token_hash):

        self.lookup_arguments.append(token_hash)

        if self.invitation is None:
            return None

        if self.invitation.token_hash != token_hash:
            return None

        return self.invitation

    def update(self, invitation):

        self.updated_invitations.append(invitation)


# ============================================================
# FAKE MEMBERSHIP REPOSITORY
# ============================================================


class FakeMembershipRepository:
    def __init__(
        self,
        membership=None,
        save_error=None,
    ):

        self.membership = membership

        self.save_error = save_error

        self.lookup_arguments = []

        self.saved_memberships = []

        self.updated_memberships = []

    def get_by_user_and_organization(
        self,
        user_id,
        organization_id,
    ):

        self.lookup_arguments.append((user_id, organization_id))

        return self.membership

    def save(self, membership):

        if self.save_error is not None:
            raise self.save_error

        self.saved_memberships.append(membership)

        self.membership = membership

    def update(self, membership):

        self.updated_memberships.append(membership)


# ============================================================
# FAKE USER REPOSITORY
# ============================================================


class FakeUserRepository:
    def __init__(self, user):

        self.user = user

        self.lookup_arguments = []

    def get_by_id(self, user_id):

        self.lookup_arguments.append(user_id)

        if self.user is None:
            return None

        if self.user.id != user_id:
            return None

        return self.user


# ============================================================
# FAKE ORGANIZATION REPOSITORY
# ============================================================


class FakeOrganizationRepository:
    def __init__(self, organization):

        self.organization = organization

        self.lookup_arguments = []

    def get_by_id(self, organization_id):

        self.lookup_arguments.append(organization_id)

        if self.organization is None:
            return None

        if self.organization.id != organization_id:
            return None

        return self.organization


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(
        self,
        invitation,
        user,
        organization,
        membership=None,
        membership_save_error=None,
    ):

        self.invitations = FakeInvitationRepository(invitation)

        self.users = FakeUserRepository(user)

        self.organizations = FakeOrganizationRepository(organization)

        self.memberships = FakeMembershipRepository(
            membership=membership,
            save_error=membership_save_error,
        )

        self.commit_calls = 0

        self.rollback_calls = 0

    def __enter__(self):

        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):

        if exc_type is not None and self.commit_calls == 0:
            self.rollback_calls += 1

        return False

    def commit(self):

        self.commit_calls += 1

    def rollback(self):

        self.rollback_calls += 1


# ============================================================
# TEST HELPERS
# ============================================================

_DEFAULT = object()


def create_invitation(
    organization_id=None,
    invited_email="sarah@example.com",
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
        invited_email=EmailAddress(invited_email),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash="hashed:valid-token",
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )


def create_user(
    user_id=None,
    email="sarah@example.com",
    is_active=True,
    email_verified_at=_DEFAULT,
):

    now = datetime.now(timezone.utc)

    if email_verified_at is _DEFAULT:
        email_verified_at = now

    return User(
        id=user_id or uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress(email),
        password_hash="test-password-hash",
        is_active=is_active,
        created_at=now,
        updated_at=now,
        email_verified_at=email_verified_at,
    )


def create_organization(organization_id):

    now = datetime.now(timezone.utc)

    return Organization(
        id=organization_id,
        name="ABC Restaurant",
        slug="abc-restaurant",
        status="active",
        created_at=now,
        updated_at=now,
    )


def create_membership(
    user_id,
    organization_id,
    role=MembershipRole.VIEWER,
    status="inactive",
):

    now = datetime.now(timezone.utc)

    return Membership(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=role,
        status=status,
        created_at=now - timedelta(days=30),
        updated_at=now - timedelta(days=1),
    )


def create_setup(
    *,
    invitation=_DEFAULT,
    user=_DEFAULT,
    organization=_DEFAULT,
    membership=None,
    membership_save_error=None,
):

    if invitation is _DEFAULT:
        invitation = create_invitation()

    if user is _DEFAULT:
        invited_email = (
            invitation.invited_email.value
            if invitation is not None
            else "sarah@example.com"
        )

        user = create_user(
            email=invited_email,
        )

    organization_id = invitation.organization_id if invitation is not None else uuid4()

    if organization is _DEFAULT:
        organization = create_organization(organization_id)

    uow = FakeUnitOfWork(
        invitation=invitation,
        user=user,
        organization=organization,
        membership=membership,
        membership_save_error=membership_save_error,
    )

    token_manager = FakeTokenManager()

    use_case = AcceptInvitation(
        unit_of_work_factory=lambda: uow,
        token_manager=token_manager,
    )

    return (
        use_case,
        uow,
        token_manager,
        invitation,
        user,
    )


# ============================================================
# TEST 1: SUCCESSFUL INVITATION ACCEPTANCE
# ============================================================


def test_accept_invitation_success():

    invitation = create_invitation()

    original_invitation_id = invitation.id

    use_case, uow, token_manager, invitation, user = create_setup(
        invitation=invitation,
    )

    now = datetime.now(timezone.utc)

    result = use_case.execute(
        raw_token="valid-token",
        authenticated_user_id=user.id,
        now=now,
    )

    assert isinstance(result, AcceptInvitationOutput)

    assert result.membership_id is not None

    assert result.organization_id == invitation.organization_id

    assert result.role == MembershipRole.EDITOR

    assert result.status == "active"

    assert result.accepted_at == now

    # Invitation lifecycle.
    assert invitation.id == original_invitation_id

    assert invitation.status == InvitationStatus.ACCEPTED

    assert invitation.accepted_at == now

    assert invitation.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]

    # New membership.
    assert len(uow.memberships.saved_memberships) == 1

    membership = uow.memberships.saved_memberships[0]

    assert membership.user_id == user.id

    assert membership.organization_id == invitation.organization_id

    assert membership.role == MembershipRole.EDITOR

    assert membership.status == "active"

    assert membership.created_at == now

    assert membership.updated_at == now

    # Transaction.
    assert uow.commit_calls == 1

    assert uow.rollback_calls == 0

    # Token hashing.
    assert token_manager.hashed_tokens == ["valid-token"]

    assert uow.invitations.lookup_arguments == ["hashed:valid-token"]


# ============================================================
# TEST 2: INVALID TOKEN IS REJECTED
# ============================================================


def test_accept_invitation_invalid_token():

    use_case, uow, token_manager, _, user = create_setup(
        invitation=None,
    )

    with pytest.raises(InvalidInvitationTokenError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1

    assert uow.users.lookup_arguments == []


# ============================================================
# TEST 3: EMPTY TOKEN IS REJECTED
# ============================================================


def test_accept_invitation_empty_token():

    use_case, uow, _, _, user = create_setup()

    with pytest.raises(InvalidInvitationTokenError):
        use_case.execute(
            raw_token="",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.invitations.lookup_arguments == []


# ============================================================
# TEST 4: ALREADY ACCEPTED INVITATION IS REJECTED
# ============================================================


def test_accept_already_accepted_invitation():

    invitation = create_invitation(
        status=InvitationStatus.ACCEPTED,
    )

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
    )

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.users.lookup_arguments == []

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 5: REVOKED INVITATION IS REJECTED
# ============================================================


def test_accept_revoked_invitation():

    invitation = create_invitation(
        status=InvitationStatus.REVOKED,
    )

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
    )

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.memberships.saved_memberships == []


# ============================================================
# TEST 6: EXPIRED PENDING INVITATION IS MARKED EXPIRED
# ============================================================


def test_accept_expired_invitation():

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation = create_invitation(
        expires_at=expires_at,
        created_at=expires_at - timedelta(days=7),
    )

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
    )

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=now,
        )

    assert invitation.status == InvitationStatus.EXPIRED

    assert invitation.expired_at == now

    assert invitation.updated_at == now

    assert uow.invitations.updated_invitations == [invitation]

    assert uow.commit_calls == 1

    assert uow.memberships.saved_memberships == []


# ============================================================
# TEST 7: USER NOT FOUND
# ============================================================


def test_accept_invitation_user_not_found():

    use_case, uow, _, _, _ = create_setup(
        user=None,
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=uuid4(),
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 8: INACTIVE USER CANNOT ACCEPT
# ============================================================


def test_inactive_user_cannot_accept_invitation():

    user = create_user(
        is_active=False,
    )

    use_case, uow, _, _, _ = create_setup(
        user=user,
    )

    with pytest.raises(InactiveUserError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 9: UNVERIFIED EMAIL CANNOT ACCEPT
# ============================================================


def test_unverified_user_cannot_accept_invitation():

    user = create_user(
        email_verified_at=None,
    )

    use_case, uow, _, _, _ = create_setup(
        user=user,
    )

    with pytest.raises(EmailNotVerifiedError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 10: EMAIL MISMATCH IS REJECTED
# ============================================================


def test_invitation_email_mismatch():

    user = create_user(
        email="another@example.com",
    )

    use_case, uow, _, invitation, _ = create_setup(
        user=user,
    )

    with pytest.raises(InvitationEmailMismatchError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert invitation.status == InvitationStatus.PENDING

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 11: EMAIL COMPARISON USES NORMALIZED EMAIL ADDRESSES
# ============================================================


def test_accept_invitation_normalizes_email_before_comparison():

    invitation = create_invitation(
        invited_email="sarah@example.com",
    )

    user = create_user(
        email="  Sarah@Example.COM  ",
    )

    use_case, uow, _, _, _ = create_setup(
        invitation=invitation,
        user=user,
    )

    result = use_case.execute(
        raw_token="valid-token",
        authenticated_user_id=user.id,
        now=datetime.now(timezone.utc),
    )

    assert result.status == "active"

    assert invitation.status == InvitationStatus.ACCEPTED

    assert uow.commit_calls == 1


# ============================================================
# TEST 12: ORGANIZATION NOT FOUND
# ============================================================


def test_accept_invitation_organization_not_found():

    use_case, uow, _, _, user = create_setup(
        organization=None,
    )

    with pytest.raises(InvitationOrganizationUnavailableError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 13: INACTIVE ORGANIZATION CANNOT ACCEPT INVITATION
# ============================================================


def test_accept_invitation_inactive_organization():

    invitation = create_invitation()

    organization = create_organization(
        invitation.organization_id,
    )

    organization.status = "inactive"

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
        organization=organization,
    )

    with pytest.raises(InvitationOrganizationUnavailableError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.commit_calls == 0


# ============================================================
# TEST 14: NEW MEMBERSHIP USES INVITATION ROLE
# ============================================================


def test_new_membership_uses_invitation_assigned_role():

    invitation = create_invitation()

    invitation.assigned_role = MembershipRole.CONTRIBUTOR

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
    )

    result = use_case.execute(
        raw_token="valid-token",
        authenticated_user_id=user.id,
        now=datetime.now(timezone.utc),
    )

    membership = uow.memberships.saved_memberships[0]

    assert membership.role == MembershipRole.CONTRIBUTOR

    assert result.role == MembershipRole.CONTRIBUTOR

    assert membership.organization_id == invitation.organization_id

    assert membership.user_id == user.id


# ============================================================
# TEST 15: EXISTING ACTIVE MEMBERSHIP IS REJECTED
# ============================================================


def test_accept_invitation_existing_active_membership():

    invitation = create_invitation()

    user = create_user()

    membership = create_membership(
        user.id,
        invitation.organization_id,
        role=MembershipRole.VIEWER,
        status="active",
    )

    use_case, uow, _, _, _ = create_setup(
        invitation=invitation,
        user=user,
        membership=membership,
    )

    with pytest.raises(ActiveOrganizationMembershipError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.memberships.saved_memberships == []

    assert uow.memberships.updated_memberships == []

    assert uow.commit_calls == 0

    assert invitation.status == InvitationStatus.PENDING


# ============================================================
# TEST 16: INACTIVE MEMBERSHIP IS REACTIVATED
# ============================================================


def test_accept_invitation_reactivates_inactive_membership():

    invitation = create_invitation()

    user = create_user()

    membership = create_membership(
        user.id,
        invitation.organization_id,
        role=MembershipRole.VIEWER,
        status="inactive",
    )

    original_id = membership.id

    original_created_at = membership.created_at

    now = datetime.now(timezone.utc)

    use_case, uow, _, _, _ = create_setup(
        invitation=invitation,
        user=user,
        membership=membership,
    )

    result = use_case.execute(
        raw_token="valid-token",
        authenticated_user_id=user.id,
        now=now,
    )

    assert result.membership_id == original_id

    assert membership.id == original_id

    assert membership.user_id == user.id

    assert membership.organization_id == invitation.organization_id

    assert membership.role == MembershipRole.EDITOR

    assert membership.status == "active"

    assert membership.created_at == original_created_at

    assert membership.updated_at == now

    assert uow.memberships.saved_memberships == []

    assert uow.memberships.updated_memberships == [membership]

    assert uow.commit_calls == 1


# ============================================================
# TEST 17: UNSUPPORTED MEMBERSHIP STATUS IS REJECTED
# ============================================================


def test_accept_invitation_invalid_existing_membership_status():

    invitation = create_invitation()

    user = create_user()

    membership = create_membership(
        user.id,
        invitation.organization_id,
        status="removed",
    )

    use_case, uow, _, _, _ = create_setup(
        invitation=invitation,
        user=user,
        membership=membership,
    )

    with pytest.raises(MembershipNotInactiveError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert invitation.status == InvitationStatus.PENDING


# ============================================================
# TEST 18: INVALID AUTHENTICATED USER ID
# ============================================================


def test_accept_invitation_invalid_user_id():

    use_case, uow, _, _, _ = create_setup()

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id="invalid-user-id",
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert uow.invitations.lookup_arguments == []


# ============================================================
# TEST 19: NAIVE TIMESTAMP IS REJECTED
# ============================================================


def test_accept_invitation_rejects_naive_timestamp():

    use_case, uow, _, _, user = create_setup()

    with pytest.raises(
        ValueError,
        match="Invitation acceptance timestamp must be timezone-aware.",
    ):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(),
        )

    assert uow.commit_calls == 0

    assert uow.invitations.lookup_arguments == []


# ============================================================
# TEST 20: MEMBERSHIP CREATION FAILURE ROLLS BACK
# ============================================================


def test_accept_invitation_membership_creation_failure_rolls_back():

    invitation = create_invitation()

    user = create_user()

    database_error = RuntimeError("Membership persistence failed.")

    use_case, uow, _, _, _ = create_setup(
        invitation=invitation,
        user=user,
        membership_save_error=database_error,
    )

    with pytest.raises(
        RuntimeError,
        match="Membership persistence failed.",
    ):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=datetime.now(timezone.utc),
        )

    assert invitation.status == InvitationStatus.PENDING

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0

    assert uow.rollback_calls == 1


# ============================================================
# TEST 21: INVITATION IS ACCEPTED ONLY ONCE
# ============================================================


def test_accept_invitation_cannot_be_reused():

    invitation = create_invitation()

    use_case, uow, _, _, user = create_setup(
        invitation=invitation,
    )

    now = datetime.now(timezone.utc)

    first_result = use_case.execute(
        raw_token="valid-token",
        authenticated_user_id=user.id,
        now=now,
    )

    assert first_result.status == "active"

    assert invitation.status == InvitationStatus.ACCEPTED

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            raw_token="valid-token",
            authenticated_user_id=user.id,
            now=now + timedelta(minutes=1),
        )

    assert uow.commit_calls == 1

    assert len(uow.memberships.saved_memberships) == 1
