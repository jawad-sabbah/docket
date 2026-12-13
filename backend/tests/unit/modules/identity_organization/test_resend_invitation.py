from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.invitation_dto import (
    ResendInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
    InvalidOrganizationContextError,
    InvitationEmailDeliveryError,
    InvitationPermissionDeniedError,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    GeneratedInvitationToken,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.resend_invitation import (
    ResendInvitation,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenHashError,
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
# FAKE TOKEN MANAGER
# ============================================================


class FakeTokenManager:
    def __init__(self):

        self.generate_calls = 0

        self.generated = GeneratedInvitationToken(
            raw_token="new-raw-invitation-token",
            token_hash="b" * 64,
        )

    def generate(self):

        self.generate_calls += 1

        return self.generated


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
# FAKE ORGANIZATION REPOSITORY
# ============================================================


class FakeOrganizationRepository:
    def __init__(self, organization):

        self.organization = organization

        self.looked_up_ids = []

    def get_by_id(self, organization_id):

        self.looked_up_ids.append(organization_id)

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
        organization,
    ):

        self.invitations = FakeInvitationRepository(invitation)

        self.organizations = FakeOrganizationRepository(organization)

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
    def __init__(self, uow, error=None):

        self.uow = uow

        self.error = error

        self.calls = []

    def execute(self, **kwargs):

        # Resend must happen after the new token hash
        # and expiration have been committed.
        if self.uow.commit_calls != 1:
            raise AssertionError("Invitation must be committed before email delivery.")

        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error


# ============================================================
# TEST HELPERS
# ============================================================


def create_context(
    role=MembershipRole.OWNER,
    organization_id=None,
):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=organization_id or uuid4(),
        membership_id=uuid4(),
        role=role,
    )


def create_invitation(
    organization_id,
    *,
    status=InvitationStatus.PENDING,
    expires_at=None,
    created_at=None,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or (now - timedelta(days=1))

    expires_at = expires_at or (now + timedelta(days=6))

    return Invitation(
        id=uuid4(),
        organization_id=organization_id,
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash="a" * 64,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )


_DEFAULT_INVITATION = object()


def create_setup(
    *,
    context=None,
    invitation=_DEFAULT_INVITATION,
    organization_status="active",
    email_error=None,
    invitation_lifetime=None,
):

    context = context or create_context()

    if invitation is _DEFAULT_INVITATION:
        invitation = create_invitation(context.organization_id)

    organization = type(
        "FakeOrganization",
        (),
        {
            "id": context.organization_id,
            "name": "ABC Restaurant",
            "status": organization_status,
        },
    )()

    uow = FakeUnitOfWork(
        invitation=invitation,
        organization=organization,
    )

    token_manager = FakeTokenManager()

    send_email = FakeSendInvitationEmail(
        uow=uow,
        error=email_error,
    )

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    use_case = ResendInvitation(
        unit_of_work_factory=lambda: uow,
        token_manager=token_manager,
        send_invitation_email=send_email,
        permission_checker=permission_checker,
        invitation_lifetime=(
            timedelta(days=7) if invitation_lifetime is None else invitation_lifetime
        ),
    )

    return (
        use_case,
        uow,
        token_manager,
        send_email,
        invitation,
    )


# ============================================================
# TEST 1: RESEND INVITATION SUCCESSFULLY
# ============================================================


def test_resend_invitation_success():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
    )

    original_token_hash = invitation.token_hash

    original_organization_id = invitation.organization_id

    original_role = invitation.assigned_role

    original_invited_email = invitation.invited_email

    original_inviter_id = invitation.invited_by_membership_id

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

    now = datetime.now(timezone.utc)

    result = use_case.execute(
        invitation_id=invitation.id,
        context=context,
        now=now,
    )

    assert isinstance(result, ResendInvitationOutput)

    assert result.id == invitation.id

    assert result.invited_email == "sarah@example.com"

    assert result.organization_id == original_organization_id

    assert result.assigned_role == original_role

    assert result.status == InvitationStatus.PENDING

    # Previous token hash is invalidated.
    assert invitation.token_hash != original_token_hash

    assert invitation.token_hash == token_manager.generated.token_hash

    # Invitation expiration is extended.
    assert invitation.expires_at == now + timedelta(days=7)

    assert invitation.updated_at == now

    # Existing invitation information is preserved.
    assert invitation.organization_id == original_organization_id

    assert invitation.assigned_role == original_role

    assert invitation.invited_email == original_invited_email

    assert invitation.invited_by_membership_id == original_inviter_id

    # No new invitation record is created.
    assert len(uow.invitations.updated_invitations) == 1

    assert uow.commit_calls == 1

    assert token_manager.generate_calls == 1

    assert len(send_email.calls) == 1

    assert send_email.calls[0]["raw_token"] == (token_manager.generated.raw_token)

    assert send_email.calls[0]["organization_name"] == ("ABC Restaurant")


# ============================================================
# TEST 2: ONLY OWNER CAN RESEND INVITATIONS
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
def test_non_owner_cannot_resend_invitation(role):

    context = create_context(role)

    use_case, uow, token_manager, send_email, invitation = create_setup(
        context=context,
    )

    with pytest.raises(InvitationPermissionDeniedError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 3: INVITATION NOT FOUND
# ============================================================


def test_resend_invitation_not_found():

    context = create_context()

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=None,
    )

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=uuid4(),
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 4: INVITATION FROM ANOTHER ORGANIZATION IS REJECTED
# ============================================================


def test_resend_invitation_from_another_organization():

    context = create_context()

    invitation = create_invitation(
        uuid4(),
    )

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.invitations.updated_invitations == []

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 5: EXPIRED PENDING INVITATION IS MARKED EXPIRED
# ============================================================


def test_resend_expired_pending_invitation():

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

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

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 6: ALREADY EXPIRED INVITATION CANNOT BE RESENT
# ============================================================


def test_resend_already_expired_invitation():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
        status=InvitationStatus.EXPIRED,
    )

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 7: REVOKED INVITATION CANNOT BE RESENT
# ============================================================


def test_resend_revoked_invitation():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
        status=InvitationStatus.REVOKED,
    )

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 8: ACCEPTED INVITATION CANNOT BE RESENT
# ============================================================


def test_resend_accepted_invitation():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
        status=InvitationStatus.ACCEPTED,
    )

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
    )

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 9: INACTIVE ORGANIZATION IS REJECTED
# ============================================================


def test_resend_invitation_inactive_organization():

    context = create_context()

    use_case, uow, token_manager, send_email, invitation = create_setup(
        context=context,
        organization_status="inactive",
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 10: EMAIL FAILURE PRESERVES ROTATED INVITATION
# ============================================================


def test_resend_email_failure_preserves_invitation():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
    )

    delivery_error = EmailDeliveryError("Failed to send invitation email.")

    use_case, uow, token_manager, send_email, _ = create_setup(
        context=context,
        invitation=invitation,
        email_error=delivery_error,
    )

    with pytest.raises(InvitationEmailDeliveryError) as exc_info:
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 1

    assert invitation.token_hash == token_manager.generated.token_hash

    assert exc_info.value.invitation_id == invitation.id

    assert exc_info.value.__cause__ is delivery_error

    assert len(send_email.calls) == 1


# ============================================================
# TEST 11: INVALID CONTEXT IS REJECTED
# ============================================================


def test_resend_invitation_invalid_context():

    context = create_context()

    use_case, uow, token_manager, send_email, invitation = create_setup(
        context=context,
    )

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            invitation_id=invitation.id,
            context=None,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 12: NAIVE TIMESTAMP IS REJECTED
# ============================================================


def test_resend_invitation_rejects_naive_timestamp():

    context = create_context()

    use_case, uow, token_manager, send_email, invitation = create_setup(
        context=context,
    )

    with pytest.raises(
        ValueError,
        match="Invitation resend timestamp must be timezone-aware.",
    ):
        use_case.execute(
            invitation_id=invitation.id,
            context=context,
            now=datetime.now(),
        )

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 13: INVITATION LIFETIME MUST BE POSITIVE
# ============================================================


@pytest.mark.parametrize(
    "lifetime",
    [
        timedelta(0),
        timedelta(days=-1),
    ],
)
def test_resend_invitation_rejects_invalid_lifetime(lifetime):

    context = create_context()

    with pytest.raises(ValueError):
        create_setup(
            context=context,
            invitation_lifetime=lifetime,
        )


# ============================================================
# TEST 14: RESEND OUTPUT DOES NOT EXPOSE TOKENS
# ============================================================


def test_resend_output_does_not_expose_tokens():

    context = create_context()

    use_case, _, _, _, invitation = create_setup(
        context=context,
    )

    result = use_case.execute(
        invitation_id=invitation.id,
        context=context,
        now=datetime.now(timezone.utc),
    )

    assert isinstance(result, ResendInvitationOutput)

    assert not hasattr(result, "raw_token")

    assert not hasattr(result, "token")

    assert not hasattr(result, "token_hash")


# ============================================================
# TEST 15: NEW TOKEN HASH MUST DIFFER FROM PREVIOUS HASH
# ============================================================


def test_invitation_resend_rejects_same_token_hash():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
    )

    now = datetime.now(timezone.utc)

    with pytest.raises(InvalidInvitationTokenHashError):
        invitation.resend(
            new_token_hash=invitation.token_hash,
            new_expires_at=now + timedelta(days=7),
            now=now,
        )


# ============================================================
# TEST 16: RESEND MUST NOT SHORTEN EXISTING EXPIRATION
# ============================================================


def test_invitation_resend_does_not_shorten_expiration():

    context = create_context()

    invitation = create_invitation(
        context.organization_id,
    )

    now = datetime.now(timezone.utc)

    original_expiration = invitation.expires_at

    invitation.resend(
        new_token_hash="b" * 64,
        new_expires_at=now + timedelta(days=1),
        now=now,
    )

    assert invitation.expires_at == original_expiration

    assert invitation.token_hash == "b" * 64

    assert invitation.updated_at == now
