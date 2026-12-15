from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.organization_member_dto import (
    ListOrganizationMembersOutput,
    OrganizationMemberOutput,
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
    get_list_organization_members,
    get_organization_context,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_organization_member as get_organization_member_use_case,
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
# FAKE LIST MEMBERS USE CASE
# ============================================================


class FakeListOrganizationMembers:
    def __init__(self, result):

        self.result = result
        self.calls = []

    def execute(self, **kwargs):

        self.calls.append(kwargs)

        return self.result


# ============================================================
# FAKE GET MEMBER USE CASE
# ============================================================


class FakeGetOrganizationMember:
    def __init__(self, result=None):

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


def create_member_output(context):

    now = datetime.now(timezone.utc)

    return OrganizationMemberOutput(
        membership_id=uuid4(),
        user_id=uuid4(),
        full_name="Sarah Haddad",
        email="sarah@example.com",
        role=MembershipRole.EDITOR,
        status="active",
        joined_at=now,
    )


def create_list_result(items=None):

    return ListOrganizationMembersOutput(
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

    member = create_member_output(context)

    fake_list_use_case = FakeListOrganizationMembers(create_list_result([member]))

    fake_details_use_case = FakeGetOrganizationMember(member)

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
    # Use case overrides
    # --------------------------------------------------------

    def override_list_members():

        return fake_list_use_case

    def override_get_member():

        return fake_details_use_case

    app.dependency_overrides[get_organization_context] = override_organization_context

    app.dependency_overrides[get_check_permission] = override_check_permission

    app.dependency_overrides[get_list_organization_members] = override_list_members

    app.dependency_overrides[get_organization_member_use_case] = override_get_member

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "context": context,
                "member": member,
                "list_use_case": fake_list_use_case,
                "details_use_case": fake_details_use_case,
                "permission_checker": permission_checker,
                "auth_state": auth_state,
            }

    finally:
        app.dependency_overrides.clear()

        app.dependency_overrides.update(original_overrides)


# ============================================================
# TEST 1: SUCCESSFUL MEMBER LISTING
# ============================================================


def test_list_organization_members_success(api_setup):

    client = api_setup["client"]

    response = client.get("/api/v1/organizations/members")

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 1

    member = body["items"][0]

    assert member["membership_id"] == str(api_setup["member"].membership_id)

    assert member["user_id"] == str(api_setup["member"].user_id)

    assert member["full_name"] == "Sarah Haddad"

    assert member["email"] == "sarah@example.com"

    assert member["role"] == "editor"

    assert member["status"] == "active"

    assert body["pagination"]["page"] == 1

    assert body["pagination"]["page_size"] == 20

    assert body["pagination"]["total_items"] == 1


# ============================================================
# TEST 2: PAGINATION PARAMETERS ARE PASSED TO USE CASE
# ============================================================


def test_list_members_pagination(api_setup):

    client = api_setup["client"]

    response = client.get("/api/v1/organizations/members?page=2&page_size=10")

    assert response.status_code == 200

    calls = api_setup["list_use_case"].calls

    assert len(calls) == 1

    assert calls[0]["context"] == api_setup["context"]

    assert calls[0]["page"] == 2

    assert calls[0]["page_size"] == 10


# ============================================================
# TEST 3: EMPTY MEMBER LIST
# ============================================================


def test_list_members_empty(api_setup):

    api_setup["list_use_case"].result = create_list_result()

    response = api_setup["client"].get("/api/v1/organizations/members")

    assert response.status_code == 200

    body = response.json()

    assert body["items"] == []

    assert body["pagination"]["total_items"] == 0

    assert body["pagination"]["total_pages"] == 0

    assert body["pagination"]["has_next"] is False


# ============================================================
# TEST 4: SUCCESSFUL MEMBER DETAILS
# ============================================================


def test_get_organization_member_success(api_setup):

    member = api_setup["member"]

    response = api_setup["client"].get(
        f"/api/v1/organizations/members/{member.membership_id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["membership_id"] == str(member.membership_id)

    assert body["user_id"] == str(member.user_id)

    assert body["full_name"] == member.full_name

    assert body["email"] == member.email

    assert body["role"] == "editor"

    assert body["status"] == "active"

    calls = api_setup["details_use_case"].calls

    assert len(calls) == 1

    assert calls[0]["membership_id"] == member.membership_id

    assert calls[0]["context"] == api_setup["context"]


# ============================================================
# TEST 5: MEMBER NOT FOUND
# ============================================================


def test_get_organization_member_not_found(api_setup):

    api_setup["details_use_case"].result = None

    response = api_setup["client"].get(f"/api/v1/organizations/members/{uuid4()}")

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")


# ============================================================
# TEST 6: INVALID MEMBERSHIP UUID
# ============================================================


def test_get_organization_member_invalid_uuid(api_setup):

    response = api_setup["client"].get("/api/v1/organizations/members/invalid-uuid")

    assert response.status_code == 422

    assert api_setup["details_use_case"].calls == []


# ============================================================
# TEST 7: AUTHENTICATION IS REQUIRED
# ============================================================


def test_members_api_unauthenticated(api_setup):

    api_setup["auth_state"]["authenticated"] = False

    response = api_setup["client"].get("/api/v1/organizations/members")

    assert response.status_code == 401

    assert api_setup["list_use_case"].calls == []


# ============================================================
# TEST 8: INSUFFICIENT PERMISSION
# ============================================================


def test_members_api_insufficient_permission(api_setup):

    api_setup["permission_checker"].allowed = False

    response = api_setup["client"].get("/api/v1/organizations/members")

    assert response.status_code == 403

    assert api_setup["list_use_case"].calls == []


# ============================================================
# TEST 9: INVALID PAGE
# ============================================================


@pytest.mark.parametrize(
    "page",
    [
        0,
        -1,
    ],
)
def test_members_api_invalid_page(api_setup, page):

    response = api_setup["client"].get(f"/api/v1/organizations/members?page={page}")

    assert response.status_code == 422

    assert api_setup["list_use_case"].calls == []


# ============================================================
# TEST 10: INVALID PAGE SIZE
# ============================================================


@pytest.mark.parametrize(
    "page_size",
    [
        0,
        -1,
        101,
    ],
)
def test_members_api_invalid_page_size(api_setup, page_size):

    response = api_setup["client"].get(
        f"/api/v1/organizations/members?page_size={page_size}"
    )

    assert response.status_code == 422

    assert api_setup["list_use_case"].calls == []


# ============================================================
# TEST 11: SENSITIVE INFORMATION IS NOT EXPOSED
# ============================================================


def test_members_api_does_not_expose_sensitive_fields(
    api_setup,
):

    response = api_setup["client"].get("/api/v1/organizations/members")

    assert response.status_code == 200

    member = response.json()["items"][0]

    assert set(member.keys()) == {
        "membership_id",
        "user_id",
        "full_name",
        "email",
        "role",
        "status",
        "joined_at",
    }

    assert "password_hash" not in response.text

    assert "access_token" not in response.text

    assert "refresh_token" not in response.text


# ============================================================
# TEST 12: PERMISSION CHECK USES VALIDATED CONTEXT
# ============================================================


def test_members_api_permission_uses_organization_context(
    api_setup,
):

    response = api_setup["client"].get("/api/v1/organizations/members")

    assert response.status_code == 200

    permission_calls = api_setup["permission_checker"].calls

    assert len(permission_calls) == 1

    assert permission_calls[0]["context"] == (api_setup["context"])

    assert permission_calls[0]["permission"].value == ("organization.manage_workspace")


# ============================================================
# TEST 13: MEMBER DETAILS USES SAME PERMISSION
# ============================================================


def test_member_details_requires_manage_workspace(
    api_setup,
):

    api_setup["permission_checker"].allowed = False

    member = api_setup["member"]

    response = api_setup["client"].get(
        f"/api/v1/organizations/members/{member.membership_id}"
    )

    assert response.status_code == 403

    assert api_setup["details_use_case"].calls == []
