from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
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


# Fake Create Organization Use Case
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


# Authenticated User Fixture
@pytest.fixture
def owner_user():

    return SimpleNamespace(
        id=uuid4(),
    )


# Test Client Fixture
@pytest.fixture
def client(owner_user):

    app.dependency_overrides.clear()

    # Simulate an authenticated user
    app.dependency_overrides[get_current_user] = lambda: owner_user

    # Avoid constructing the real use case
    app.dependency_overrides[get_create_organization] = lambda: FakeCreateOrganization()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Helper: Override Create Organization Use Case
def override_create_organization(fake_use_case):

    app.dependency_overrides[get_create_organization] = lambda: fake_use_case


# TEST 1: Successful organization creation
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

    assert fake_use_case.received_data.name == ("Acme Corporation")

    assert fake_use_case.owner_user_id == owner_user.id


# TEST 2: Owner ID comes from authenticated user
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

    assert fake_use_case.owner_user_id == owner_user.id


# TEST 3: Organization name is stripped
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

    assert fake_use_case.received_data.name == ("Acme Corporation")


# TEST 4: Unauthenticated user cannot create organization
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


# TEST 5: Missing organization name
def test_create_organization_missing_name(client):

    response = client.post(
        "/api/v1/organizations",
        json={},
    )

    assert response.status_code == 422


# TEST 6: Empty organization name
def test_create_organization_empty_name(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "",
        },
    )

    assert response.status_code == 422


# TEST 7: Whitespace-only organization name
def test_create_organization_whitespace_name(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "     ",
        },
    )

    assert response.status_code == 422


# TEST 8: Organization name exceeds maximum length
def test_create_organization_long_name(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "A" * 151,
        },
    )

    assert response.status_code == 422


# TEST 9: Client cannot provide user_id
def test_create_organization_rejects_user_id(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "user_id": str(uuid4()),
        },
    )

    assert response.status_code == 422


# TEST 10: Client cannot provide role
def test_create_organization_rejects_role(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "role": "owner",
        },
    )

    assert response.status_code == 422


# TEST 11: Client cannot provide slug
def test_create_organization_rejects_slug(client):

    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Acme Corporation",
            "slug": "custom-slug",
        },
    )

    assert response.status_code == 422


# TEST 12: Slug unavailable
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

    assert response.json()["error"]["code"] == ("ORGANIZATION_SLUG_UNAVAILABLE")

    assert fake_use_case.calls == 1


# TEST 13: Response does not expose internal information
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
