from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.dto.invitation_dto import (
    AcceptInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    InvalidAccessTokenError,
    InvitationEmailMismatchError,
    InvitationOrganizationUnavailableError,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
    MembershipNotInactiveError,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_accept_invitation,
    get_current_user,
)

# ============================================================
# FAKE ACCEPT INVITATION USE CASE
# ============================================================


class FakeAcceptInvitation:
    def __init__(self, error=None):

        self.error = error

        self.calls = 0

        self.received_arguments = None

        self.result = AcceptInvitationOutput(
            membership_id=uuid4(),
            organization_id=uuid4(),
            role=MembershipRole.EDITOR,
            status="active",
            accepted_at=datetime.now(timezone.utc),
        )

    def execute(
        self,
        *,
        raw_token,
        authenticated_user_id,
        now,
    ):

        self.calls += 1

        self.received_arguments = {
            "raw_token": raw_token,
            "authenticated_user_id": authenticated_user_id,
            "now": now,
        }

        if self.error is not None:
            raise self.error

        return self.result


# ============================================================
# TEST FIXTURE
# ============================================================


@pytest.fixture
def api_setup():

    app.dependency_overrides.clear()

    current_user = AuthenticateUserOutput(
        user_id=uuid4(),
        session_id=uuid4(),
        full_name="Sarah Haddad",
        email="sarah@example.com",
    )

    fake_use_case = FakeAcceptInvitation()

    app.dependency_overrides[get_current_user] = lambda: current_user

    app.dependency_overrides[get_accept_invitation] = lambda: fake_use_case

    with TestClient(app) as client:
        yield client, current_user, fake_use_case

    app.dependency_overrides.clear()


# ============================================================
# TEST 1: SUCCESSFUL INVITATION ACCEPTANCE
# ============================================================


def test_accept_invitation_success(api_setup):

    client, current_user, fake_use_case = api_setup

    raw_token = "valid-raw-invitation-token"

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": raw_token,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["membership_id"] == str(fake_use_case.result.membership_id)

    assert body["organization_id"] == str(fake_use_case.result.organization_id)

    assert body["role"] == "editor"

    assert body["status"] == "active"

    assert body["accepted_at"] is not None

    assert fake_use_case.calls == 1

    assert fake_use_case.received_arguments["raw_token"] == raw_token

    assert (
        fake_use_case.received_arguments["authenticated_user_id"]
        == current_user.user_id
    )

    assert fake_use_case.received_arguments["now"].tzinfo is not None


# ============================================================
# TEST 2: ACCEPTANCE DOES NOT REQUIRE ORGANIZATION HEADER
# ============================================================


def test_accept_invitation_does_not_require_organization_context(
    api_setup,
):

    client, _, fake_use_case = api_setup

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 200

    assert fake_use_case.calls == 1


# ============================================================
# TEST 3: AUTHENTICATION IS REQUIRED
# ============================================================


def test_accept_invitation_unauthenticated(api_setup):

    client, _, fake_use_case = api_setup

    def reject_authentication():

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    app.dependency_overrides[get_current_user] = reject_authentication

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 401

    assert fake_use_case.calls == 0


# ============================================================
# TEST 4: INVALID INVITATION TOKEN
# ============================================================


def test_accept_invitation_invalid_token(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvalidInvitationTokenError("Invalid invitation token.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "invalid-token",
        },
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == ("INVALID_INVITATION_TOKEN")


# ============================================================
# TEST 5: EXPIRED INVITATION
# ============================================================


def test_accept_invitation_expired(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvitationExpiredError("Invitation expired.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "expired-token",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_EXPIRED")


# ============================================================
# TEST 6: REVOKED OR ALREADY ACCEPTED INVITATION
# ============================================================


def test_accept_invitation_not_pending(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvitationNotPendingError("Invitation is no longer pending.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "used-token",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_NOT_PENDING")


# ============================================================
# TEST 7: AUTHENTICATED EMAIL DOES NOT MATCH
# ============================================================


def test_accept_invitation_email_mismatch(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvitationEmailMismatchError("Email mismatch.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("INVITATION_EMAIL_MISMATCH")


# ============================================================
# TEST 8: EMAIL IS NOT VERIFIED
# ============================================================


def test_accept_invitation_email_not_verified(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = EmailNotVerifiedError("Email is not verified.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("EMAIL_NOT_VERIFIED")


# ============================================================
# TEST 9: INACTIVE USER
# ============================================================


def test_accept_invitation_inactive_user(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InactiveUserError("Account is inactive.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("INACTIVE_USER")


# ============================================================
# TEST 10: EXISTING ACTIVE MEMBERSHIP
# ============================================================


def test_accept_invitation_existing_membership(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = ActiveOrganizationMembershipError("Already an active member.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS")


# ============================================================
# TEST 11: ORGANIZATION UNAVAILABLE
# ============================================================


def test_accept_invitation_organization_unavailable(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvitationOrganizationUnavailableError(
        "Organization unavailable."
    )

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_ORGANIZATION_UNAVAILABLE")


# ============================================================
# TEST 12: INVALID AUTHENTICATED USER
# ============================================================


def test_accept_invitation_invalid_access_token(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = InvalidAccessTokenError("Invalid authenticated user.")

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 401

    assert response.json()["error"]["code"] == ("INVALID_ACCESS_TOKEN")


# ============================================================
# TEST 13: INVALID MEMBERSHIP STATE
# ============================================================


def test_accept_invitation_invalid_membership_state(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.error = MembershipNotInactiveError(
        "Membership cannot be reactivated."
    )

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVALID_MEMBERSHIP_STATE")


# ============================================================
# TEST 14: EMPTY TOKEN IS REJECTED
# ============================================================


def test_accept_invitation_empty_token(api_setup):

    client, _, fake_use_case = api_setup

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "",
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 15: MISSING TOKEN IS REJECTED
# ============================================================


def test_accept_invitation_missing_token(api_setup):

    client, _, fake_use_case = api_setup

    response = client.post(
        "/api/v1/invitations/accept",
        json={},
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 16: CLIENT CANNOT PROVIDE ORGANIZATION OR ROLE
# ============================================================


def test_accept_invitation_rejects_client_supplied_role_and_organization(
    api_setup,
):

    client, _, fake_use_case = api_setup

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
            "organization_id": str(uuid4()),
            "role": "owner",
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0


# ============================================================
# TEST 17: RESPONSE DOES NOT EXPOSE TOKEN INFORMATION
# ============================================================


def test_accept_invitation_response_does_not_expose_tokens(
    api_setup,
):

    client, _, _ = api_setup

    raw_token = "secret-invitation-token"

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": raw_token,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body.keys()) == {
        "membership_id",
        "organization_id",
        "role",
        "status",
        "accepted_at",
    }

    assert raw_token not in response.text

    assert "token_hash" not in body

    assert "raw_token" not in body


# ============================================================
# TEST 18: RESPONSE USES THE ROLE FROM THE USE CASE
# ============================================================


def test_accept_invitation_response_uses_assigned_role(api_setup):

    client, _, fake_use_case = api_setup

    fake_use_case.result = AcceptInvitationOutput(
        membership_id=uuid4(),
        organization_id=uuid4(),
        role=MembershipRole.CONTRIBUTOR,
        status="active",
        accepted_at=datetime.now(timezone.utc),
    )

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "valid-token",
        },
    )

    assert response.status_code == 200

    assert response.json()["role"] == "contributor"


# ============================================================
# TEST 19: TOKEN EXCEEDING MAXIMUM LENGTH IS REJECTED
# ============================================================


def test_accept_invitation_long_token(api_setup):

    client, _, fake_use_case = api_setup

    response = client.post(
        "/api/v1/invitations/accept",
        json={
            "token": "a" * 513,
        },
    )

    assert response.status_code == 422

    assert fake_use_case.calls == 0
