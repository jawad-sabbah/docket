from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.organization_member_dto import (
    RemoveOrganizationMemberOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
)
from app.modules.identity_organization.domain.exceptions import (
    LastActiveOrganizationOwnerError,
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OrganizationOwnerModificationNotAllowedError,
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
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_remove_organization_member as get_remove_member_use_case,
)

# ============================================================
# FAKE PERMISSION CHECKER
# ============================================================


class FakeCheckPermission:
    def __init__(self, allowed=True):

        self.allowed = allowed
        self.calls = []

    def execute(self, *, context, permission):

        self.calls.append(
            {
                "context": context,
                "permission": permission,
            }
        )

        return self.allowed


# ============================================================
# FAKE REMOVE MEMBER USE CASE
# ============================================================


class FakeRemoveOrganizationMember:
    def __init__(self, result=None, error=None):

        self.result = result
        self.error = error
        self.calls = []

    def execute(self, **kwargs):

        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error

        return self.result


# ============================================================
# TEST HELPERS
# ============================================================


def create_context():

    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.ADMINISTRATOR,
    )


def create_result():

    return RemoveOrganizationMemberOutput(
        acting_user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        previous_role=MembershipRole.EDITOR,
        previous_status="active",
        new_status="inactive",
        removed_at=datetime.now(timezone.utc),
    )


# ============================================================
# API FIXTURE
# ============================================================


@pytest.fixture
def api_setup():

    original_overrides = app.dependency_overrides.copy()

    context = create_context()

    fake_use_case = FakeRemoveOrganizationMember(result=create_result())

    permission_checker = FakeCheckPermission()

    auth_state = {
        "authenticated": True,
    }

    # --------------------------------------------------------
    # Organization context
    # --------------------------------------------------------

    def override_organization_context():

        if not auth_state["authenticated"]:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        return context

    # --------------------------------------------------------
    # Permission checker
    # --------------------------------------------------------

    def override_check_permission():

        return permission_checker

    # --------------------------------------------------------
    # Use case
    # --------------------------------------------------------

    def override_remove_member():

        return fake_use_case

    app.dependency_overrides[get_organization_context] = override_organization_context

    app.dependency_overrides[get_check_permission] = override_check_permission

    app.dependency_overrides[get_remove_member_use_case] = override_remove_member

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "context": context,
                "use_case": fake_use_case,
                "permission_checker": permission_checker,
                "auth_state": auth_state,
            }

    finally:
        app.dependency_overrides.clear()

        app.dependency_overrides.update(original_overrides)


# ============================================================
# TEST 1: SUCCESSFUL MEMBER REMOVAL
# ============================================================


def test_remove_organization_member_success(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].delete(
        f"/api/v1/organizations/members/{membership_id}"
    )

    assert response.status_code == 200

    body = response.json()

    result = api_setup["use_case"].result

    assert body == {
        "acting_user_id": str(result.acting_user_id),
        "organization_id": str(result.organization_id),
        "membership_id": str(result.membership_id),
        "previous_role": "editor",
        "previous_status": "active",
        "new_status": "inactive",
        "removed_at": result.removed_at.isoformat().replace(
            "+00:00",
            "Z",
        ),
    }


# ============================================================
# TEST 2: MEMBERSHIP ID COMES FROM URL
# ============================================================


def test_remove_member_uses_membership_id_from_url(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].delete(
        f"/api/v1/organizations/members/{membership_id}"
    )

    assert response.status_code == 200

    calls = api_setup["use_case"].calls

    assert len(calls) == 1

    assert calls[0]["membership_id"] == membership_id


# ============================================================
# TEST 3: VALIDATED ORGANIZATION CONTEXT IS PASSED
# ============================================================


def test_remove_member_uses_organization_context(api_setup):

    api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert api_setup["use_case"].calls[0]["context"] is api_setup["context"]


# ============================================================
# TEST 4: AUTHENTICATION IS REQUIRED
# ============================================================


def test_remove_member_unauthenticated(api_setup):

    api_setup["auth_state"]["authenticated"] = False

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 401

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 5: INSUFFICIENT ROUTE PERMISSION
# ============================================================


def test_remove_member_insufficient_permission(api_setup):

    api_setup["permission_checker"].allowed = False

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 403

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 6: ROUTE REQUIRES MANAGE WORKSPACE PERMISSION
# ============================================================


def test_remove_member_requires_manage_workspace(api_setup):

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 200

    calls = api_setup["permission_checker"].calls

    assert len(calls) == 1

    assert calls[0]["permission"] == Permission.MANAGE_WORKSPACE

    assert calls[0]["context"] == api_setup["context"]


# ============================================================
# TEST 7: INVALID MEMBERSHIP UUID
# ============================================================


def test_remove_member_invalid_uuid(api_setup):

    response = api_setup["client"].delete("/api/v1/organizations/members/invalid-uuid")

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 8: MEMBER NOT FOUND
# ============================================================


def test_remove_member_not_found(api_setup):

    api_setup["use_case"].error = MembershipNotFoundError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")


# ============================================================
# TEST 9: USE CASE PERMISSION DENIED
# ============================================================


def test_remove_member_use_case_permission_denied(api_setup):

    api_setup["use_case"].error = MembershipPermissionDeniedError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("MEMBERSHIP_PERMISSION_DENIED")


# ============================================================
# TEST 10: OWNER MODIFICATION IS FORBIDDEN
# ============================================================


def test_remove_member_owner_modification_forbidden(api_setup):

    api_setup["use_case"].error = OrganizationOwnerModificationNotAllowedError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 403

    assert response.json()["error"]["code"] == (
        "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED"
    )


# ============================================================
# TEST 11: LAST OWNER CANNOT BE REMOVED
# ============================================================


def test_remove_member_last_owner_conflict(api_setup):

    api_setup["use_case"].error = LastActiveOrganizationOwnerError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("LAST_ACTIVE_ORGANIZATION_OWNER")


# ============================================================
# TEST 12: ALREADY INACTIVE MEMBERSHIP
# ============================================================


def test_remove_member_already_inactive(api_setup):

    api_setup["use_case"].error = MembershipAlreadyInactiveError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("MEMBERSHIP_ALREADY_INACTIVE")


# ============================================================
# TEST 13: INVALID MEMBERSHIP STATE
# ============================================================


def test_remove_member_invalid_state(api_setup):

    api_setup["use_case"].error = MembershipNotActiveError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("MEMBERSHIP_NOT_ACTIVE")


# ============================================================
# TEST 14: INVALID ORGANIZATION CONTEXT
# ============================================================


def test_remove_member_invalid_organization_context(api_setup):

    api_setup["use_case"].error = InvalidOrganizationContextError()

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("ORGANIZATION_ACCESS_DENIED")


# ============================================================
# TEST 15: RESPONSE EXCLUDES SENSITIVE INFORMATION
# ============================================================


def test_remove_member_response_excludes_sensitive_data(
    api_setup,
):

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 200

    body = response.json()

    assert set(body.keys()) == {
        "acting_user_id",
        "organization_id",
        "membership_id",
        "previous_role",
        "previous_status",
        "new_status",
        "removed_at",
    }

    assert "password_hash" not in response.text

    assert "access_token" not in response.text

    assert "refresh_token" not in response.text


# ============================================================
# TEST 16: REMOVE MEMBER DOES NOT ACCEPT REQUEST BODY
# ============================================================


def test_remove_member_does_not_require_request_body(api_setup):

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 200

    assert api_setup["use_case"].calls[0]["membership_id"]


# ============================================================
# TEST 17: REMOVE MEMBER PASSES TIMEZONE-AWARE TIMESTAMP
# ============================================================


def test_remove_member_passes_aware_timestamp(api_setup):

    response = api_setup["client"].delete(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 200

    now = api_setup["use_case"].calls[0]["now"]

    assert now.tzinfo is not None

    assert now.utcoffset() is not None
