from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.organization_member_dto import (
    UpdateMemberRoleOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidMembershipRoleError,
    LastActiveOrganizationOwnerError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OrganizationOwnerModificationNotAllowedError,
    OwnerRoleAssignmentNotAllowedError,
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
    get_update_member_role as get_update_member_role_use_case,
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
# FAKE UPDATE MEMBER ROLE USE CASE
# ============================================================


class FakeUpdateMemberRole:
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
        role=MembershipRole.OWNER,
    )


def create_result():

    return UpdateMemberRoleOutput(
        acting_user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        previous_role=MembershipRole.EDITOR,
        new_role=MembershipRole.CONTRIBUTOR,
        modified_at=datetime.now(timezone.utc),
    )


# ============================================================
# API FIXTURE
# ============================================================


@pytest.fixture
def api_setup():

    original_overrides = app.dependency_overrides.copy()

    context = create_context()

    fake_use_case = FakeUpdateMemberRole(result=create_result())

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

    def override_update_member_role():

        return fake_use_case

    app.dependency_overrides[get_organization_context] = override_organization_context

    app.dependency_overrides[get_check_permission] = override_check_permission

    app.dependency_overrides[get_update_member_role_use_case] = (
        override_update_member_role
    )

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
# TEST 1: SUCCESSFUL ROLE UPDATE
# ============================================================


def test_update_member_role_success(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "contributor",
        },
    )

    assert response.status_code == 200

    body = response.json()

    result = api_setup["use_case"].result

    assert body == {
        "acting_user_id": str(result.acting_user_id),
        "organization_id": str(result.organization_id),
        "membership_id": str(result.membership_id),
        "previous_role": "editor",
        "new_role": "contributor",
        "modified_at": result.modified_at.isoformat().replace(
            "+00:00",
            "Z",
        ),
    }


# ============================================================
# TEST 2: MEMBERSHIP ID COMES FROM URL
# ============================================================


def test_update_member_role_uses_membership_id_from_url(
    api_setup,
):

    membership_id = uuid4()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "viewer",
        },
    )

    assert response.status_code == 200

    calls = api_setup["use_case"].calls

    assert len(calls) == 1

    assert calls[0]["membership_id"] == membership_id


# ============================================================
# TEST 3: NEW ROLE IS PASSED TO USE CASE
# ============================================================


def test_update_member_role_passes_requested_role(api_setup):

    membership_id = uuid4()

    api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "administrator",
        },
    )

    assert api_setup["use_case"].calls[0]["new_role"] == MembershipRole.ADMINISTRATOR


# ============================================================
# TEST 4: VALIDATED ORGANIZATION CONTEXT IS PASSED
# ============================================================


def test_update_member_role_uses_organization_context(
    api_setup,
):

    membership_id = uuid4()

    api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "editor",
        },
    )

    assert api_setup["use_case"].calls[0]["context"] is api_setup["context"]


# ============================================================
# TEST 5: OWNER ROLE CANNOT BE ASSIGNED
# ============================================================


def test_update_member_role_rejects_owner(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "owner",
        },
    )

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 6: INVALID ROLE IS REJECTED
# ============================================================


def test_update_member_role_invalid_role(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={
            "new_role": "super_admin",
        },
    )

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 7: MISSING ROLE IS REJECTED
# ============================================================


def test_update_member_role_missing_role(api_setup):

    membership_id = uuid4()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{membership_id}/role",
        json={},
    )

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 8: UNAUTHENTICATED REQUEST
# ============================================================


def test_update_member_role_unauthenticated(api_setup):

    api_setup["auth_state"]["authenticated"] = False

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 401

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 9: INSUFFICIENT ROUTE PERMISSION
# ============================================================


def test_update_member_role_insufficient_permission(
    api_setup,
):

    api_setup["permission_checker"].allowed = False

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 403

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 10: ROUTE REQUIRES ASSIGN ROLES PERMISSION
# ============================================================


def test_update_member_role_requires_assign_roles(
    api_setup,
):

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 200

    calls = api_setup["permission_checker"].calls

    assert len(calls) == 1

    assert calls[0]["permission"] == Permission.ASSIGN_ROLES

    assert calls[0]["context"] == api_setup["context"]


# ============================================================
# TEST 11: INVALID MEMBERSHIP UUID
# ============================================================


def test_update_member_role_invalid_uuid(api_setup):

    response = api_setup["client"].patch(
        "/api/v1/organizations/members/invalid-uuid/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 422

    assert api_setup["use_case"].calls == []


# ============================================================
# TEST 12: MEMBER NOT FOUND
# ============================================================


def test_update_member_role_not_found(api_setup):

    api_setup["use_case"].error = MembershipNotFoundError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")


# ============================================================
# TEST 13: PERMISSION DENIED BY USE CASE
# ============================================================


def test_update_member_role_use_case_permission_denied(
    api_setup,
):

    api_setup["use_case"].error = MembershipPermissionDeniedError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("MEMBERSHIP_PERMISSION_DENIED")


# ============================================================
# TEST 14: OWNER MODIFICATION IS FORBIDDEN
# ============================================================


def test_update_member_role_owner_modification_forbidden(
    api_setup,
):

    api_setup["use_case"].error = OrganizationOwnerModificationNotAllowedError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == (
        "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED"
    )


# ============================================================
# TEST 15: LAST OWNER CONFLICT
# ============================================================


def test_update_member_role_last_owner_conflict(api_setup):

    api_setup["use_case"].error = LastActiveOrganizationOwnerError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("LAST_ACTIVE_ORGANIZATION_OWNER")


# ============================================================
# TEST 16: INACTIVE MEMBERSHIP CONFLICT
# ============================================================


def test_update_member_role_inactive_membership(api_setup):

    api_setup["use_case"].error = MembershipNotActiveError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("MEMBERSHIP_NOT_ACTIVE")


# ============================================================
# TEST 17: OWNER ASSIGNMENT DOMAIN ERROR
# ============================================================


def test_update_member_role_owner_assignment_error(api_setup):

    api_setup["use_case"].error = OwnerRoleAssignmentNotAllowedError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == ("OWNER_ROLE_ASSIGNMENT_NOT_ALLOWED")


# ============================================================
# TEST 18: INVALID ROLE DOMAIN ERROR
# ============================================================


def test_update_member_role_invalid_domain_role(api_setup):

    api_setup["use_case"].error = InvalidMembershipRoleError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 422

    assert response.json()["error"]["code"] == ("INVALID_MEMBERSHIP_ROLE")


# ============================================================
# TEST 19: INVALID ORGANIZATION CONTEXT
# ============================================================


def test_update_member_role_invalid_organization_context(
    api_setup,
):

    api_setup["use_case"].error = InvalidOrganizationContextError()

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("ORGANIZATION_ACCESS_DENIED")


# ============================================================
# TEST 20: SENSITIVE INFORMATION IS NOT EXPOSED
# ============================================================


def test_update_member_role_response_excludes_sensitive_data(
    api_setup,
):

    response = api_setup["client"].patch(
        f"/api/v1/organizations/members/{uuid4()}/role",
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body.keys()) == {
        "acting_user_id",
        "organization_id",
        "membership_id",
        "previous_role",
        "new_role",
        "modified_at",
    }

    assert "password_hash" not in response.text

    assert "access_token" not in response.text

    assert "refresh_token" not in response.text
