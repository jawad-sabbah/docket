from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.invitation_dto import (
    ResendInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvitationEmailDeliveryError,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationNotPendingError,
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
    get_organization_context,
    get_resend_invitation,
)

# ============================================================
# FAKE RESEND INVITATION USE CASE
# ============================================================


class FakeResendInvitation:
    def __init__(self, error=None):

        self.error = error

        self.calls = 0

        self.received_invitation_id = None
        self.received_context = None
        self.received_now = None

        self.result = ResendInvitationOutput(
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
        invitation_id,
        context,
        now,
    ):

        self.calls += 1

        self.received_invitation_id = invitation_id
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

        self.allowed = True

        self.checked_permissions = []

    def execute(self, *, context, permission):

        self.checked_permissions.append(permission)

        return self.allowed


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

    fake_use_case = FakeResendInvitation()

    checker = FakeCheckPermission()

    app.dependency_overrides[get_organization_context] = lambda: context

    app.dependency_overrides[get_check_permission] = lambda: checker

    app.dependency_overrides[get_resend_invitation] = lambda: fake_use_case

    with TestClient(app) as client:
        yield client, context, fake_use_case, checker

    app.dependency_overrides.clear()


# ============================================================
# TEST 1: SUCCESSFUL RESEND
# ============================================================


def test_resend_invitation_success(api_setup):

    client, context, fake_use_case, checker = api_setup

    invitation_id = uuid4()

    response = client.post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"] == str(fake_use_case.result.id)

    assert body["invited_email"] == "sarah@example.com"

    assert body["assigned_role"] == "editor"

    assert body["status"] == "pending"

    assert fake_use_case.calls == 1

    assert fake_use_case.received_invitation_id == invitation_id

    assert fake_use_case.received_context is context

    assert fake_use_case.received_now.tzinfo is not None

    assert checker.checked_permissions == [Permission.INVITE_MEMBERS]


# ============================================================
# TEST 2: AUTHENTICATION IS REQUIRED
# ============================================================


def test_resend_invitation_unauthenticated(api_setup):

    client, context, fake_use_case, _ = api_setup

    def reject_authentication():

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    app.dependency_overrides[get_organization_context] = reject_authentication

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 401

    assert fake_use_case.calls == 0


# ============================================================
# TEST 3: INVITATION PERMISSION IS REQUIRED
# ============================================================


def test_resend_invitation_requires_permission(api_setup):

    client, context, fake_use_case, checker = api_setup

    checker.allowed = False

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 403

    assert fake_use_case.calls == 0


# ============================================================
# TEST 4: INVITATION NOT FOUND
# ============================================================


def test_resend_invitation_not_found(api_setup):

    client, context, fake_use_case, _ = api_setup

    fake_use_case.error = InvitationNotFoundError("Invitation not found.")

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("INVITATION_NOT_FOUND")


# ============================================================
# TEST 5: EXPIRED INVITATION
# ============================================================


def test_resend_invitation_expired(api_setup):

    client, context, fake_use_case, _ = api_setup

    fake_use_case.error = InvitationExpiredError("Invitation has expired.")

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_EXPIRED")


# ============================================================
# TEST 6: NON-PENDING INVITATION
# ============================================================


def test_resend_invitation_not_pending(api_setup):

    client, context, fake_use_case, _ = api_setup

    fake_use_case.error = InvitationNotPendingError("Invitation is no longer pending.")

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_NOT_PENDING")


# ============================================================
# TEST 7: EMAIL DELIVERY FAILURE
# ============================================================


def test_resend_invitation_email_delivery_failure(api_setup):

    client, context, fake_use_case, _ = api_setup

    invitation_id = uuid4()

    fake_use_case.error = InvitationEmailDeliveryError(
        invitation_id=invitation_id,
    )

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 503

    body = response.json()

    assert body["error"]["code"] == ("INVITATION_EMAIL_DELIVERY_FAILED")

    assert body["error"]["invitation_id"] == str(invitation_id)


# ============================================================
# TEST 8: INVALID INVITATION UUID
# ============================================================


def test_resend_invitation_invalid_uuid(api_setup):

    client, context, fake_use_case, _ = api_setup

    response = client.post(
        "/api/v1/organizations/invitations/invalid-uuid/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 9: RESPONSE DOES NOT EXPOSE TOKENS
# ============================================================


def test_resend_invitation_response_does_not_expose_tokens(api_setup):

    client, context, _, _ = api_setup

    response = client.post(
        f"/api/v1/organizations/invitations/{uuid4()}/resend",
        headers={
            "X-Organization-ID": str(context.organization_id),
        },
    )

    assert response.status_code == 200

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
