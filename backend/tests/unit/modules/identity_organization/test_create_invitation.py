from dataclasses import fields
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.invitation_dto import (
    CreateInvitationOutput,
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
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationRoleError,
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


class FakeUserRepository:
    def get_by_email(self, email):
        return None


class FakeMembershipRepository:
    def get_by_user_and_organization(
        self,
        user_id,
        organization_id,
    ):
        return None


# ============================================================
# FAKE TOKEN MANAGER
# ============================================================


class FakeTokenManager:
    def __init__(self):

        self.generate_calls = 0

        self.generated = GeneratedInvitationToken(
            raw_token="raw-secret-invitation-token",
            token_hash="a" * 64,
        )

    def generate(self):

        self.generate_calls += 1

        return self.generated


# ============================================================
# FAKE INVITATION REPOSITORY
# ============================================================


class FakeInvitationRepository:
    def __init__(self):

        self.added_invitations = []

    def add(self, invitation):

        self.added_invitations.append(invitation)

    def get_pending_by_email_and_organization(
        self,
        invited_email,
        organization_id,
        now,
    ):
        return []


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

    def get_by_id_for_update(self, organization_id):
        return self.get_by_id(organization_id)


# ============================================================
# FAKE UNIT OF WORK
# ============================================================


class FakeUnitOfWork:
    def __init__(self, organization):

        self.users = FakeUserRepository()

        self.memberships = FakeMembershipRepository()

        self.organizations = FakeOrganizationRepository(organization)

        self.invitations = FakeInvitationRepository()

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

        # Email must only be sent after database commit.
        if self.uow.commit_calls != 1:
            raise AssertionError("Invitation must be committed before email delivery.")

        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error


# ============================================================
# TEST HELPERS
# ============================================================


def create_context(role=MembershipRole.OWNER):

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=role,
    )


def create_organization(organization_id):

    now = datetime.now(timezone.utc)

    return SimpleNamespace(
        id=organization_id,
        name="ABC Restaurant",
        slug="abc-restaurant",
        status="active",
        created_at=now,
        updated_at=now,
    )


def create_setup(
    context=None,
    organization=None,
    email_error=None,
    invitation_lifetime=None,
):

    context = context or create_context()

    organization = organization or create_organization(context.organization_id)

    uow = FakeUnitOfWork(organization)

    token_manager = FakeTokenManager()

    send_email = FakeSendInvitationEmail(
        uow=uow,
        error=email_error,
    )

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    use_case = CreateInvitation(
        unit_of_work_factory=lambda: uow,
        token_manager=token_manager,
        send_invitation_email=send_email,
        permission_checker=permission_checker,
        invitation_lifetime=(
            timedelta(days=7) if invitation_lifetime is None else invitation_lifetime
        ),
    )

    return use_case, uow, token_manager, send_email


def execute_create_invitation(
    use_case,
    context=None,
    assigned_role=MembershipRole.EDITOR,
    now=None,
):

    context = context or create_context()

    return use_case.execute(
        invited_email=EmailAddress("Sarah@Example.com"),
        assigned_role=assigned_role,
        context=context,
        now=now or datetime.now(timezone.utc),
    )


# ============================================================
# TEST 1: CREATE INVITATION SUCCESSFULLY
# ============================================================


def test_create_invitation_success():

    context = create_context()

    use_case, uow, token_manager, send_email = create_setup(
        context=context,
    )

    now = datetime.now(timezone.utc)

    result = execute_create_invitation(
        use_case,
        context=context,
        now=now,
    )

    assert isinstance(result, CreateInvitationOutput)

    assert result.invited_email == "sarah@example.com"

    assert result.organization_id == context.organization_id

    assert result.assigned_role == MembershipRole.EDITOR

    assert result.status == InvitationStatus.PENDING

    assert result.expires_at == now + timedelta(days=7)

    assert len(uow.invitations.added_invitations) == 1

    assert uow.commit_calls == 1

    assert token_manager.generate_calls == 1

    assert len(send_email.calls) == 1


# ============================================================
# TEST 2: INVITATION USES VALIDATED ORGANIZATION CONTEXT
# ============================================================


def test_invitation_uses_context_organization():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    invitation = uow.invitations.added_invitations[0]

    assert invitation.organization_id == context.organization_id

    assert uow.organizations.looked_up_ids == [context.organization_id]


# ============================================================
# TEST 3: INVITER MEMBERSHIP COMES FROM CONTEXT
# ============================================================


def test_invitation_uses_context_membership_id():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    invitation = uow.invitations.added_invitations[0]

    assert invitation.invited_by_membership_id == (context.membership_id)


# ============================================================
# TEST 4: OWNER CAN ASSIGN ALL APPROVED ROLES
# ============================================================


@pytest.mark.parametrize(
    "assigned_role",
    [
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_owner_can_assign_approved_roles(assigned_role):

    context = create_context(MembershipRole.OWNER)

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
        assigned_role=assigned_role,
    )

    invitation = uow.invitations.added_invitations[0]

    assert invitation.assigned_role == assigned_role


# ============================================================
# TEST 5: ADMINISTRATOR CANNOT CREATE INVITATION
# ============================================================


def test_administrator_cannot_create_invitation():

    context = create_context(MembershipRole.ADMINISTRATOR)

    use_case, uow, token_manager, send_email = create_setup(
        context=context,
    )

    with pytest.raises(InvitationPermissionDeniedError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.invitations.added_invitations == []

    assert uow.commit_calls == 0

    assert token_manager.generate_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 6: EDITOR CANNOT CREATE INVITATION
# ============================================================


def test_editor_cannot_create_invitation():

    context = create_context(MembershipRole.EDITOR)

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(InvitationPermissionDeniedError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 7: CONTRIBUTOR CANNOT CREATE INVITATION
# ============================================================


def test_contributor_cannot_create_invitation():

    context = create_context(MembershipRole.CONTRIBUTOR)

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(InvitationPermissionDeniedError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 8: VIEWER CANNOT CREATE INVITATION
# ============================================================


def test_viewer_cannot_create_invitation():

    context = create_context(MembershipRole.VIEWER)

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(InvitationPermissionDeniedError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 9: UNKNOWN ORGANIZATION IS REJECTED
# ============================================================


def test_create_invitation_unknown_organization():

    context = create_context()

    use_case, uow, token_manager, send_email = create_setup(
        context=context,
        organization=None,
    )

    # Use an explicit repository that returns no organization.
    uow.organizations.organization = None

    with pytest.raises(InvalidOrganizationContextError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.invitations.added_invitations == []

    assert uow.commit_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 10: INACTIVE ORGANIZATION IS REJECTED
# ============================================================


def test_create_invitation_inactive_organization():

    context = create_context()

    organization = create_organization(context.organization_id)

    organization.status = "inactive"

    use_case, uow, _, send_email = create_setup(
        context=context,
        organization=organization,
    )

    with pytest.raises(InvalidOrganizationContextError):
        execute_create_invitation(
            use_case,
            context=context,
        )

    assert uow.invitations.added_invitations == []

    assert uow.commit_calls == 0

    assert send_email.calls == []


# ============================================================
# TEST 11: INVALID ROLE IS REJECTED
# ============================================================


def test_create_invitation_invalid_role():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(InvalidInvitationRoleError):
        execute_create_invitation(
            use_case,
            context=context,
            assigned_role="super_admin",
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 12: INVALID ORGANIZATION CONTEXT IS REJECTED
# ============================================================


def test_create_invitation_invalid_context():

    use_case, uow, _, _ = create_setup()

    with pytest.raises(InvalidOrganizationContextError):
        use_case.execute(
            invited_email=EmailAddress("sarah@example.com"),
            assigned_role=MembershipRole.EDITOR,
            context=None,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 13: EMAIL MUST BE EMAIL ADDRESS VALUE OBJECT
# ============================================================


def test_create_invitation_requires_email_address():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(TypeError):
        use_case.execute(
            invited_email="sarah@example.com",
            assigned_role=MembershipRole.EDITOR,
            context=context,
            now=datetime.now(timezone.utc),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 14: INVITATION TOKEN HASH IS STORED
# ============================================================


def test_create_invitation_stores_token_hash():

    context = create_context()

    use_case, uow, token_manager, _ = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    invitation = uow.invitations.added_invitations[0]

    assert invitation.token_hash == (token_manager.generated.token_hash)

    assert invitation.token_hash != (token_manager.generated.raw_token)


# ============================================================
# TEST 15: RAW TOKEN IS SENT TO EMAIL USE CASE
# ============================================================


def test_raw_token_is_sent_only_to_email_use_case():

    context = create_context()

    use_case, _, token_manager, send_email = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    assert send_email.calls[0]["raw_token"] == (token_manager.generated.raw_token)


# ============================================================
# TEST 16: DATABASE COMMIT HAPPENS BEFORE EMAIL
# ============================================================


def test_invitation_is_committed_before_email():

    context = create_context()

    use_case, uow, _, send_email = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    assert uow.commit_calls == 1

    assert len(send_email.calls) == 1


# ============================================================
# TEST 17: EMAIL FAILURE DOES NOT ROLLBACK INVITATION
# ============================================================


def test_email_failure_preserves_committed_invitation():

    context = create_context()

    email_error = EmailDeliveryError("Failed to send invitation email.")

    use_case, uow, _, send_email = create_setup(
        context=context,
        email_error=email_error,
    )

    with pytest.raises(InvitationEmailDeliveryError) as exc_info:
        execute_create_invitation(
            use_case,
            context=context,
        )

    invitation = uow.invitations.added_invitations[0]

    # Invitation was successfully persisted.
    assert invitation is not None

    assert uow.commit_calls == 1

    # Email delivery was attempted.
    assert len(send_email.calls) == 1

    # The exception contains the persisted invitation ID.
    assert exc_info.value.invitation_id == invitation.id

    # The original email error is preserved.
    assert exc_info.value.__cause__ is email_error

    # The specialized exception is also an EmailDeliveryError.
    assert isinstance(exc_info.value, EmailDeliveryError)


# ============================================================
# TEST 18: RAW TOKEN IS NOT RETURNED
# ============================================================


def test_create_invitation_output_does_not_expose_token():

    context = create_context()

    use_case, _, _, _ = create_setup(
        context=context,
    )

    result = execute_create_invitation(
        use_case,
        context=context,
    )

    output_fields = {field.name for field in fields(CreateInvitationOutput)}

    assert "raw_token" not in output_fields

    assert "token" not in output_fields

    assert "token_hash" not in output_fields

    assert not hasattr(result, "raw_token")

    assert not hasattr(result, "token_hash")


# ============================================================
# TEST 19: INVITATION LIFETIME MUST BE POSITIVE
# ============================================================


@pytest.mark.parametrize(
    "lifetime",
    [
        timedelta(0),
        timedelta(days=-1),
    ],
)
def test_create_invitation_rejects_invalid_lifetime(lifetime):

    context = create_context()

    with pytest.raises(ValueError):
        create_setup(
            context=context,
            invitation_lifetime=lifetime,
        )


# ============================================================
# TEST 20: NAIVE TIMESTAMP IS REJECTED
# ============================================================


def test_create_invitation_rejects_naive_timestamp():

    context = create_context()

    use_case, uow, _, _ = create_setup(
        context=context,
    )

    with pytest.raises(
        ValueError,
        match="Invitation creation timestamp must be timezone-aware.",
    ):
        use_case.execute(
            invited_email=EmailAddress("sarah@example.com"),
            assigned_role=MembershipRole.EDITOR,
            context=context,
            now=datetime.now(),
        )

    assert uow.commit_calls == 0


# ============================================================
# TEST 21: INVITATION EMAIL RECEIVES CORRECT ORGANIZATION
# ============================================================


def test_invitation_email_receives_organization_name():

    context = create_context()

    use_case, _, _, send_email = create_setup(
        context=context,
    )

    execute_create_invitation(
        use_case,
        context=context,
    )

    assert send_email.calls[0]["organization_name"] == ("ABC Restaurant")
