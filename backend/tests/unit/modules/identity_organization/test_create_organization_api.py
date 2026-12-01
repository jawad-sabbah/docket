from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.dto.organization_dto import (
    CreateOrganizationInput,
    CreateOrganizationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    OrganizationSlugUnavailableError,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_create_organization,
    get_current_user,
)

SUCCESS_MESSAGE = "Organization created successfully."


# =========================================================
# FAKE CREATE ORGANIZATION USE CASE
# =========================================================


class FakeCreateOrganization:
    def __init__(self, error=None):
        self.error = error
        self.received_data = None
        self.owner_user_id = None
        self.calls = 0

        self.result = CreateOrganizationOutput(
            id=uuid4(),
            name="Acme Corporation",
            slug="acme-corporation",
            status="active",
            role=MembershipRole.OWNER,
        )

    def execute(self, data, *, owner_user_id):
        self.calls += 1
        self.received_data = data
        self.owner_user_id = owner_user_id

        if self.error is not None:
            raise self.error

        return self.result


# =========================================================
# AUTHENTICATED USER FIXTURE
# =========================================================


@pytest.fixture
def owner_user():
    return AuthenticateUserOutput(
        user_id=uuid4(),
        session_id=uuid4(),
        full_name="Test Owner",
        email="owner@example.com",
    )


# =========================================================
# TEST CLIENT FIXTURE
# =========================================================


@pytest.fixture
def client(owner_user):
    app.dependency_overrides.clear()

    # Simulate an authenticated user.
    app.dependency_overrides[get_current_user] = lambda: owner_user

    # Avoid constructing the real use case.
    app.dependency_overrides[get_create_organization] = lambda: FakeCreateOrganization()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# =========================================================
# HELPER: OVERRIDE CREATE ORGANIZATION USE CASE
# =========================================================


def override_create_organization(fake_use_case):
    app.dependency_overrides[get_create_organization] = lambda: fake_use_case


# =========================================================
# TEST 1: SUCCESSFUL ORGANIZATION CREATION
# =========================================================


def test_create_organization_success(
    client,
    owner_user,
):
    fake_use_case = FakeCreateOrganization()

    override_create_organization(fake_use_case)

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body == {
        "id": str(fake_use_case.result.id),
        "name": "Acme Corporation",
        "slug": "acme-corporation",
        "status": "active",
        "role": "owner",
    }

    assert fake_use_case.calls == 1

    assert isinstance(
        fake_use_case.received_data,
        CreateOrganizationInput,
    )

    assert fake_use_case.received_data.name == "Acme Corporation"

    assert fake_use_case.owner_user_id == owner_user.user_id


# =========================================================
# TEST 2: OWNER ID COMES FROM AUTHENTICATED USER
# =========================================================


def test_create_organization_uses_authenticated_user(
    client,
    owner_user,
):
    fake_use_case = FakeCreateOrganization()

    override_create_organization(fake_use_case)

    client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
        },
    )

    assert fake_use_case.owner_user_id == owner_user.user_id


# =========================================================
# TEST 3: ORGANIZATION NAME IS STRIPPED
# =========================================================


def test_create_organization_strips_name(client):
    fake_use_case = FakeCreateOrganization()

    override_create_organization(fake_use_case)

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "  Acme Corporation  ",
        },
    )

    assert response.status_code == 201

    assert fake_use_case.received_data.name == "Acme Corporation"


# =========================================================
# TEST 4: UNAUTHENTICATED USER CANNOT CREATE ORGANIZATION
# =========================================================


def test_create_organization_unauthenticated():
    app.dependency_overrides.clear()

    fake_use_case = FakeCreateOrganization()

    def reject_authentication():
        raise HTTPException(
            status_code=401,
            detail="Not authenticated.",
        )

    app.dependency_overrides[get_current_user] = reject_authentication

    app.dependency_overrides[get_create_organization] = lambda: fake_use_case

    try:
        with TestClient(app) as test_client:
            response = test_client.post(
                "/api/v1/organizations",
                json={
                    "name": "Acme Corporation",
                },
            )

        assert response.status_code == 401

        assert fake_use_case.calls == 0

    finally:
        app.dependency_overrides.clear()


# =========================================================
# TEST 5: MISSING ORGANIZATION NAME
# =========================================================


def test_create_organization_missing_name(client):
    response = client.post(
        "/api/v1/organizations",
        json={},
    )

    assert response.status_code == 422


# =========================================================
# TEST 6: EMPTY ORGANIZATION NAME
# =========================================================


def test_create_organization_empty_name(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "",
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 7: WHITESPACE-ONLY ORGANIZATION NAME
# =========================================================


def test_create_organization_whitespace_name(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "     ",
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 8: ORGANIZATION NAME EXCEEDS MAXIMUM LENGTH
# =========================================================


def test_create_organization_long_name(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "A" * 151,
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 9: CLIENT CANNOT PROVIDE USER ID
# =========================================================


def test_create_organization_rejects_user_id(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "user_id": str(uuid4()),
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 10: CLIENT CANNOT PROVIDE ROLE
# =========================================================


def test_create_organization_rejects_role(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "role": "owner",
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 11: CLIENT CANNOT PROVIDE SLUG
# =========================================================


def test_create_organization_rejects_slug(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "slug": "custom-slug",
        },
    )

    assert response.status_code == 422


# =========================================================
# TEST 12: SLUG UNAVAILABLE
# =========================================================


def test_create_organization_slug_unavailable(client):
    fake_use_case = FakeCreateOrganization(
        error=OrganizationSlugUnavailableError(
            "Unable to generate a unique organization slug."
        )
    )

    override_create_organization(fake_use_case)

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == "ORGANIZATION_SLUG_UNAVAILABLE"

    assert fake_use_case.calls == 1


# =========================================================
# TEST 13: RESPONSE CONTAINS ONLY PUBLIC FIELDS
# =========================================================


def test_create_organization_response_contains_only_public_fields(
    client,
):
    fake_use_case = FakeCreateOrganization()

    override_create_organization(fake_use_case)

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert set(body.keys()) == {
        "id",
        "name",
        "slug",
        "status",
        "role",
    }

    assert "user_id" not in body
    assert "password" not in body
    assert "password_hash" not in body


# =========================================================
# TEST 14: CLIENT CANNOT PROVIDE ORGANIZATION ID
# =========================================================


def test_create_organization_rejects_organization_id(client):

    fake_use_case = FakeCreateOrganization()

    override_create_organization(fake_use_case)

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "organization_id": str(uuid4()),
        },
    )

    assert response.status_code == 422

    # The application use case must not execute
    # when the client supplies an organization ID.

    assert fake_use_case.calls == 0
