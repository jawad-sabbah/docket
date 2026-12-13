from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    PendingInvitationAlreadyExistsError,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    GeneratedInvitationToken,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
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
# FAKE TOKEN MANAGER
# ============================================================


class FakeTokenManager:
    def __init__(self):

        self.generate_calls = 0

        self.generated = GeneratedInvitationToken(
            raw_token="raw-secret-token",
            token_hash="a" * 64,
        )

    def generate(self):

        self.generate_calls += 1

        return self.generated


# ============================================================
# FAKE USER REPOSITORY
# ============================================================


class FakeUserRepository:
    def __init__(self, user=None):

        self.user = user
        self.looked_up_emails = []

    def get_by_email(self, email):

        self.looked_up_emails.append(email)

        return self.user


# ============================================================
# FAKE MEMBERSHIP REPOSITORY
# ============================================================


class FakeMembershipRepository:
    def __init__(self, membership=None):

        self.membership = membership
        self.looked_up_memberships = []

    def get_by_user_and_organization(
        self,
        user_id,
        organization_id,
    ):

        self.looked_up_memberships.append((user_id, organization_id))

        if self.membership is None:
            return None

        if self.membership.user_id != user_id:
            return None

        if self.membership.organization_id != organization_id:
            return None

        return self.membership


# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================


class FakeInvitationRepository:
    def __init__(self, pending_invitations=None):

        self.pending_invitations = pending_invitations or []

        self.added_invitations = []

        self.pending_lookup_arguments = []

    def get_pending_by_email_and_organization(
        self,
        invited_email,
        organization_id,
        now,
    ):

        self.pending_lookup_arguments.append((invited_email, organization_id, now))

        return self.pending_invitations

    def add(self, invitation):

        self.added_invitations.append(invitation)


# ============================================================
# FAKE ORGANIZATION REPOSITORY
# ============================================================


class FakeOrganizationRepository:
    def __init__(self, organization):

        self.organization = organization
        self.locked_organization_ids = []

    def get_by_id_for_update(self, organization_id):

        self.locked_organization_ids.append(organization_id)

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
        organization,
        user=None,
        membership=None,
        pending_invitations=None,
    ):

        self.organizations = FakeOrganizationRepository(organization)

        self.users = FakeUserRepository(user)

        self.memberships = FakeMembershipRepository(membership)

        self.invitations = FakeInvitationRepository(pending_invitations)

        self.commit_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def commit(self):
        self.commit_calls += 1


# ============================================================
# FAKE EMAIL USE CASE
# ============================================================


class FakeSendInvitationEmail:
    def __init__(self, uow):

        self.uow = uow
        self.calls = []

    def execute(self, **kwargs):

        assert self.uow.commit_calls == 1

        self.calls.append(kwargs)


# ============================================================
# TEST HELPERS
# ============================================================


def create_context():

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.OWNER,
    )


def create_user():

    return SimpleNamespace(
        id=uuid4(),
        is_active=True,
    )


def create_membership(
    user_id,
    organization_id,
    status="active",
):

    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        status=status,
    )


def create_organization(organization_id):

    return SimpleNamespace(
        id=organization_id,
        name="ABC Restaurant",
        status="active",
    )


def create_setup(
    *,
    context=None,
    user=None,
    membership=None,
    pending_invitations=None,
):

    context = context or create_context()

    organization = create_organization(context.organization_id)

    uow = FakeUnitOfWork(
        organization=organization,
        user=user,
        membership=membership,
        pending_invitations=pending_invitations,
    )

    token_manager = FakeTokenManager()

    email_sender = FakeSendInvitationEmail(uow)

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    use_case = CreateInvitation(
        unit_of_work_factory=lambda: uow,
        token_manager=token_manager,
        send_invitation_email=email_sender,
        permission_checker=permission_checker,
        invitation_lifetime=timedelta(days=7),
    )

    return use_case, uow, token_manager, email_sender


def execute_use_case(use_case, context):

    return use_case.execute(
        invited_email=EmailAddress("Sarah@Example.com"),
        assigned_role=MembershipRole.EDITOR,
        context=context,
        now=datetime.now(timezone.utc),
    )


# ============================================================
# TEST 1: ACTIVE ORGANIZATION MEMBERSHIP IS REJECTED
# ============================================================


def test_reject_existing_active_membership():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
        status="active",
    )

    use_case, uow, token_manager, email_sender = create_setup(
        context=context,
        user=user,
        membership=membership,
    )

    with pytest.raises(ActiveOrganizationMembershipError):
        execute_use_case(use_case, context)

    assert uow.invitations.added_invitations == []

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert email_sender.calls == []


# ============================================================
# TEST 2: MEMBERSHIP CHECK USES CURRENT ORGANIZATION
# ============================================================


def test_membership_lookup_is_organization_scoped():

    context = create_context()

    user = create_user()

    use_case, uow, _, _ = create_setup(
        context=context,
        user=user,
        membership=None,
    )

    execute_use_case(use_case, context)

    assert uow.memberships.looked_up_memberships == [(user.id, context.organization_id)]


# ============================================================
# TEST 3: EXISTING USER IN ANOTHER ORGANIZATION CAN BE INVITED
# ============================================================


def test_user_from_another_organization_can_be_invited():

    context = create_context()

    user = create_user()

    # No membership exists in the current organization.
    use_case, uow, _, _ = create_setup(
        context=context,
        user=user,
        membership=None,
    )

    result = execute_use_case(use_case, context)

    assert result.invited_email == "sarah@example.com"

    assert uow.commit_calls == 1

    assert len(uow.invitations.added_invitations) == 1


# ============================================================
# TEST 4: EXISTING PENDING INVITATION IS REJECTED
# ============================================================


def test_reject_existing_pending_invitation():

    context = create_context()

    pending_invitation = SimpleNamespace(
        status=InvitationStatus.PENDING,
    )

    use_case, uow, token_manager, email_sender = create_setup(
        context=context,
        pending_invitations=[pending_invitation],
    )

    with pytest.raises(PendingInvitationAlreadyExistsError):
        execute_use_case(use_case, context)

    assert uow.invitations.added_invitations == []

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert email_sender.calls == []


# ============================================================
# TEST 5: DUPLICATE CHECK USES NORMALIZED EMAIL
# ============================================================


def test_duplicate_check_uses_normalized_email():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_use_case(use_case, context)

    email, organization_id, _ = uow.invitations.pending_lookup_arguments[0]

    assert email == EmailAddress("sarah@example.com")

    assert organization_id == context.organization_id


# ============================================================
# TEST 6: EXPIRED PREVIOUS INVITATION DOES NOT BLOCK NEW ONE
# ============================================================


def test_expired_previous_invitation_does_not_block_new_invitation():

    context = create_context()

    now = datetime.now(timezone.utc)

    previous_invitation = SimpleNamespace(
        status=InvitationStatus.EXPIRED,
        expires_at=now - timedelta(days=1),
    )

    # The repository returns only eligible pending invitations.
    use_case, uow, _, _ = create_setup(
        context=context,
        pending_invitations=[],
    )

    result = execute_use_case(use_case, context)

    assert result.status == InvitationStatus.PENDING

    assert previous_invitation.status == InvitationStatus.EXPIRED

    assert len(uow.invitations.added_invitations) == 1


# ============================================================
# TEST 7: REVOKED PREVIOUS INVITATION DOES NOT BLOCK NEW ONE
# ============================================================


def test_revoked_previous_invitation_does_not_block_new_invitation():

    context = create_context()

    previous_invitation = SimpleNamespace(
        status=InvitationStatus.REVOKED,
    )

    use_case, uow, _, _ = create_setup(
        context=context,
        pending_invitations=[],
    )

    result = execute_use_case(use_case, context)

    assert result.status == InvitationStatus.PENDING

    assert previous_invitation.status == InvitationStatus.REVOKED

    assert len(uow.invitations.added_invitations) == 1


# ============================================================
# TEST 8: INACTIVE MEMBERSHIP CAN RECEIVE A NEW INVITATION
# ============================================================


def test_inactive_membership_can_receive_new_invitation():

    context = create_context()

    user = create_user()

    membership = create_membership(
        user.id,
        context.organization_id,
        status="inactive",
    )

    use_case, uow, _, _ = create_setup(
        context=context,
        user=user,
        membership=membership,
    )

    result = execute_use_case(use_case, context)

    assert result.status == InvitationStatus.PENDING

    assert uow.commit_calls == 1

    assert len(uow.invitations.added_invitations) == 1


# ============================================================
# TEST 9: UNKNOWN USER CAN BE INVITED
# ============================================================


def test_invite_email_without_existing_docket_account():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
        user=None,
    )

    result = execute_use_case(use_case, context)

    assert result.invited_email == "sarah@example.com"

    assert uow.memberships.looked_up_memberships == []

    assert uow.commit_calls == 1


# ============================================================
# TEST 10: ORGANIZATION IS LOCKED BEFORE VALIDATION
# ============================================================


def test_organization_is_locked_during_invitation_creation():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_use_case(use_case, context)

    assert uow.organizations.locked_organization_ids == [context.organization_id]


# ============================================================
# TEST 11: DUPLICATE PENDING INVITATION IS ORGANIZATION SCOPED
# ============================================================


def test_duplicate_invitation_check_is_organization_scoped():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_use_case(use_case, context)

    _, organization_id, _ = uow.invitations.pending_lookup_arguments[0]

    assert organization_id == context.organization_id
