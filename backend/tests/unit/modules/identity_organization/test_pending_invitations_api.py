from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.invitation_dto import (
    InvitationInviterOutput,
    ListPendingInvitationsOutput,
    PendingInvitationOutput,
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
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    get_check_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_list_pending_invitations,
    get_organization_context,
)

# ============================================================
# FAKE PERMISSION CHECKER
# ============================================================


class FakeCheckPermission:
    def __init__(self, allowed=True):

        self.allowed = allowed
        self.calls = []

    def execute(self, context, permission):

        self.calls.append(
            {
                "context": context,
                "permission": permission,
            }
        )

        return self.allowed


# ============================================================
# FAKE LIST PENDING INVITATIONS USE CASE
# ============================================================


class FakeListPendingInvitations:
    def __init__(self, result):

        self.result = result
        self.calls = []

    def execute(self, **kwargs):

        self.calls.append(kwargs)

        return self.result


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


def create_inviter_output():

    return InvitationInviterOutput(
        user_id=uuid4(),
        full_name="Ahmad Nasr",
        email="ahmad@example.com",
    )


def create_invitation_output(invited_by=None):

    now = datetime.now(timezone.utc)

    return PendingInvitationOutput(
        invitation_id=uuid4(),
        invited_email="sarah@example.com",
        assigned_role=MembershipRole.EDITOR,
        status=InvitationStatus.PENDING,
        invited_by=invited_by,
        created_at=now,
        expires_at=now,
    )


def create_list_result(items=None):

    return ListPendingInvitationsOutput(
        items=items or [],
        page=1,
        page_size=20,
        total_items=len(items or []),
        total_pages=1 if items else 0,
        has_next=False,
        has_previous=False,
    )


# ============================================================
# API FIXTURE
# ============================================================


@pytest.fixture
def api_setup():

    original_overrides = app.dependency_overrides.copy()

    context = create_context()

    inviter = create_inviter_output()

    invitation = create_invitation_output(invited_by=inviter)

    fake_use_case = FakeListPendingInvitations(create_list_result([invitation]))

    permission_checker = FakeCheckPermission()

    auth_state = {
        "authenticated": True,
    }

    # --------------------------------------------------------
    # Organization context override
    # --------------------------------------------------------

    def override_organization_context():

        if not auth_state["authenticated"]:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        return context

    # --------------------------------------------------------
    # Permission checker override
    # --------------------------------------------------------

    def override_check_permission():

        return permission_checker

    # --------------------------------------------------------
    # Use case override
    # --------------------------------------------------------

    def override_list_pending_invitations():

        return fake_use_case

    app.dependency_overrides[get_organization_context] = override_organization_context

    app.dependency_overrides[get_check_permission] = override_check_permission

    app.dependency_overrides[get_list_pending_invitations] = (
        override_list_pending_invitations
    )

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "context": context,
                "inviter": inviter,
                "invitation": invitation,
                "use_case": fake_use_case,
                "permission_checker": permission_checker,
                "auth_state": auth_state,
            }

    finally:
        app.dependency_overrides.clear()

        app.dependency_overrides.update(original_overrides)


# ============================================================
# TEST 1: SUCCESSFUL PENDING INVITATION LISTING
# ============================================================


def test_list_pending_invitations_success(api_setup):

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 1

    invitation = body["items"][0]

    assert invitation["invitation_id"] == str(api_setup["invitation"].invitation_id)

    assert invitation["invited_email"] == "sarah@example.com"

    assert invitation["assigned_role"] == "editor"

    assert invitation["status"] == "pending"

    assert invitation["invited_by"]["user_id"] == str(api_setup["inviter"].user_id)

    assert invitation["invited_by"]["full_name"] == "Ahmad Nasr"

    assert invitation["invited_by"]["email"] == "ahmad@example.com"

    assert body["pagination"]["page"] == 1

    assert body["pagination"]["page_size"] == 20

    assert body["pagination"]["total_items"] == 1


# ============================================================
# TEST 2: PAGINATION PARAMETERS ARE PASSED TO USE CASE
# ============================================================


def test_pending_invitations_pagination(api_setup):

    response = api_setup["client"].get(
        "/api/v1/organizations/invitations?page=2&page_size=10"
    )

    assert response.status_code == 200

    calls = api_setup["use_case"].calls

    assert len(calls) == 1

    assert calls[0]["context"] == api_setup["context"]

    assert calls[0]["page"] == 2

    assert calls[0]["page_size"] == 10

    assert calls[0]["now"].tzinfo is not None


# ============================================================
# TEST 3: EMPTY PENDING INVITATION LIST
# ============================================================


def test_pending_invitations_empty(api_setup):

    api_setup["use_case"].result = create_list_result()

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    body = response.json()

    assert body["items"] == []

    assert body["pagination"]["total_items"] == 0

    assert body["pagination"]["total_pages"] == 0

    assert body["pagination"]["has_next"] is False


# ============================================================
# TEST 4: INVITATION WITHOUT INVITER INFORMATION
# ============================================================


def test_pending_invitation_without_inviter(api_setup):

    invitation = create_invitation_output(invited_by=None)

    api_setup["use_case"].result = create_list_result([invitation])

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    body = response.json()

    assert body["items"][0]["invited_by"] is None


# ============================================================
# TEST 5: AUTHENTICATION IS REQUIRED
# ============================================================


def test_pending_invitations_unauthenticated(api_setup):

    api_setup["auth_state"]["authenticated"] = False

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 401

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 6: INSUFFICIENT PERMISSION
# ============================================================


def test_pending_invitations_insufficient_permission(api_setup):

    api_setup["permission_checker"].allowed = False

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 403

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 7: INVALID PAGE
# ============================================================


@pytest.mark.parametrize(
    "page",
    [
        0,
        -1,
    ],
)
def test_pending_invitations_invalid_page(api_setup, page):

    response = api_setup["client"].get(f"/api/v1/organizations/invitations?page={page}")

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 8: INVALID PAGE SIZE
# ============================================================


@pytest.mark.parametrize(
    "page_size",
    [
        0,
        -1,
        101,
    ],
)
def test_pending_invitations_invalid_page_size(
    api_setup,
    page_size,
):

    response = api_setup["client"].get(
        f"/api/v1/organizations/invitations?page_size={page_size}"
    )

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 9: RESPONSE CONTAINS ONLY PENDING INVITATIONS
# ============================================================


def test_pending_invitations_response_status(api_setup):

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    invitations = response.json()["items"]

    assert all(invitation["status"] == "pending" for invitation in invitations)


# ============================================================
# TEST 10: INVITATION TOKENS ARE NEVER EXPOSED
# ============================================================


def test_pending_invitations_do_not_expose_tokens(api_setup):

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    invitation = response.json()["items"][0]

    assert set(invitation.keys()) == {
        "invitation_id",
        "invited_email",
        "assigned_role",
        "status",
        "invited_by",
        "created_at",
        "expires_at",
    }

    assert "token" not in response.text.lower()

    assert "token_hash" not in response.text.lower()

    assert "password_hash" not in response.text.lower()


# ============================================================
# TEST 11: PERMISSION CHECK USES VALIDATED CONTEXT
# ============================================================


def test_pending_invitations_permission_uses_context(
    api_setup,
):

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    calls = api_setup["permission_checker"].calls

    assert len(calls) == 1

    assert calls[0]["context"] == api_setup["context"]

    assert calls[0]["permission"].value == ("organization.manage_workspace")


# ============================================================
# TEST 12: INVITATION USE CASE RECEIVES ORGANIZATION CONTEXT
# ============================================================


def test_pending_invitations_uses_organization_context(
    api_setup,
):

    response = api_setup["client"].get("/api/v1/organizations/invitations")

    assert response.status_code == 200

    calls = api_setup["use_case"].calls

    assert len(calls) == 1

    assert calls[0]["context"].organization_id == (api_setup["context"].organization_id)
