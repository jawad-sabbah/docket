from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.invitation_dto import (
    CreateInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    InvitationEmailDeliveryError,
    PendingInvitationAlreadyExistsError,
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
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    get_check_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_create_invitation,
    get_organization_context,
)

# ============================================================
# FAKE CREATE INVITATION USE CASE
# ============================================================


class FakeCreateInvitation:
    def __init__(self, error=None):

        self.error = error

        self.calls = 0

        self.received_email = None
        self.received_role = None
        self.received_context = None
        self.received_now = None

        self.result = CreateInvitationOutput(
            id=uuid4(),
            invited_email="sarah@example.com",
            organization_id=uuid4(),
            assigned_role=MembershipRole.EDITOR,
            status=InvitationStatus.PENDING,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

    def execute(
        self,
        *,
        invited_email,
        assigned_role,
        context,
        now,
    ):

        self.calls += 1

        self.received_email = invited_email
        self.received_role = assigned_role
        self.received_context = context
        self.received_now = now

        if self.error is not None:
            raise self.error

        return self.result


# ============================================================
# FAKE PERMISSION CHECKER
# ============================================================


class FakeCheckPermission:
    def __init__(self):

        self.allowed_permissions = {
            Permission.INVITE_MEMBERS: True,
            Permission.ASSIGN_ROLES: True,
        }

        self.checked_permissions = []
        self.received_contexts = []

    def execute(self, *, context, permission):

        self.checked_permissions.append(permission)

        self.received_contexts.append(context)

        return self.allowed_permissions.get(
            permission,
            False,
        )


# ============================================================
# TEST FIXTURE
# ============================================================


@pytest.fixture
def api_setup():

    app.dependency_overrides.clear()

    context = OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.OWNER,
    )

    fake_use_case = FakeCreateInvitation()

    fake_permission_checker = FakeCheckPermission()

    app.dependency_overrides[get_organization_context] = lambda: context

    app.dependency_overrides[get_check_permission] = lambda: fake_permission_checker

    app.dependency_overrides[get_create_invitation] = lambda: fake_use_case

    with TestClient(app) as client:
        yield (
            client,
            context,
            fake_use_case,
            fake_permission_checker,
        )

    app.dependency_overrides.clear()


# ============================================================
# TEST 1: SUCCESSFUL INVITATION CREATION
# ============================================================


def test_create_invitation_success(api_setup):

    client, context, fake_use_case, checker = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body == {
        "id": str(fake_use_case.result.id),
        "invited_email": "sarah@example.com",
        "organization_id": str(fake_use_case.result.organization_id),
        "assigned_role": "editor",
        "status": "pending",
        "expires_at": body["expires_at"],
    }

    actual_expires_at = datetime.fromisoformat(
        body["expires_at"].replace("Z", "+00:00")
    )

    assert actual_expires_at == fake_use_case.result.expires_at

    assert fake_use_case.calls == 1

    assert fake_use_case.received_email == EmailAddress("sarah@example.com")

    assert fake_use_case.received_role == MembershipRole.EDITOR

    assert fake_use_case.received_context is context

    assert fake_use_case.received_now.tzinfo is not None

    assert Permission.INVITE_MEMBERS in checker.checked_permissions

    assert Permission.ASSIGN_ROLES in checker.checked_permissions


# ============================================================
# TEST 2: EMAIL IS NORMALIZED BEFORE USE CASE EXECUTION
# ============================================================


def test_create_invitation_normalizes_email(api_setup):

    client, context, fake_use_case, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "  Sarah@Example.COM  ",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 201

    assert fake_use_case.received_email == EmailAddress("sarah@example.com")


# ============================================================
# TEST 3: UNAUTHENTICATED USER IS REJECTED
# ============================================================


def test_create_invitation_unauthenticated(api_setup):

    client, context, fake_use_case, _ = api_setup

    def reject_authentication():

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    app.dependency_overrides[get_organization_context] = reject_authentication

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 401

    assert fake_use_case.calls == 0


# ============================================================
# TEST 4: INVITATION PERMISSION IS REQUIRED
# ============================================================


def test_create_invitation_requires_invite_permission(api_setup):

    client, context, fake_use_case, checker = api_setup

    checker.allowed_permissions[Permission.INVITE_MEMBERS] = False

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 403

    assert fake_use_case.calls == 0


# ============================================================
# TEST 5: ROLE ASSIGNMENT PERMISSION IS REQUIRED
# ============================================================


def test_create_invitation_requires_assign_roles_permission(api_setup):

    client, context, fake_use_case, checker = api_setup

    checker.allowed_permissions[Permission.ASSIGN_ROLES] = False

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "viewer",
        },
    )

    assert response.status_code == 403

    assert fake_use_case.calls == 0


# ============================================================
# TEST 6: INVALID EMAIL IS REJECTED
# ============================================================


def test_create_invitation_invalid_email(api_setup):

    client, context, fake_use_case, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "invalid-email",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 7: UNSUPPORTED ROLE IS REJECTED
# ============================================================


def test_create_invitation_invalid_role(api_setup):

    client, context, fake_use_case, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "super_admin",
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 8: CLIENT CANNOT PROVIDE ORGANIZATION ID
# ============================================================


def test_create_invitation_rejects_organization_id(api_setup):

    client, context, fake_use_case, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
            "organization_id": str(uuid4()),
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 9: ACTIVE MEMBERSHIP CONFLICT
# ============================================================


def test_create_invitation_active_membership_conflict(api_setup):

    client, context, fake_use_case, _ = api_setup

    fake_use_case.error = ActiveOrganizationMembershipError("Already an active member.")

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS")


# ============================================================
# TEST 10: DUPLICATE PENDING INVITATION CONFLICT
# ============================================================


def test_create_invitation_duplicate_pending_conflict(api_setup):

    client, context, fake_use_case, _ = api_setup

    fake_use_case.error = PendingInvitationAlreadyExistsError(
        "Pending invitation already exists."
    )

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("PENDING_INVITATION_ALREADY_EXISTS")


# ============================================================
# TEST 11: EMAIL DELIVERY FAILURE RETURNS INVITATION ID
# ============================================================


def test_create_invitation_email_delivery_failure(api_setup):

    client, context, fake_use_case, _ = api_setup

    invitation_id = uuid4()

    fake_use_case.error = InvitationEmailDeliveryError(
        invitation_id=invitation_id,
    )

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 503

    body = response.json()

    assert body["error"]["code"] == ("INVITATION_EMAIL_DELIVERY_FAILED")

    assert body["error"]["invitation_id"] == str(invitation_id)


# ============================================================
# TEST 12: RESPONSE NEVER EXPOSES TOKEN INFORMATION
# ============================================================


def test_create_invitation_response_does_not_expose_token(api_setup):

    client, context, _, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
        json={
            "invited_email": "sarah@example.com",
            "assigned_role": "editor",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert set(body.keys()) == {
        "id",
        "invited_email",
        "organization_id",
        "assigned_role",
        "status",
        "expires_at",
    }

    assert "token" not in body
    assert "raw_token" not in body
    assert "token_hash" not in body
    assert "invited_by_membership_id" not in body
