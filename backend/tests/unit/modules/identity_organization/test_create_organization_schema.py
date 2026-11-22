from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.presentation.api.schemas.create_organization_schema import (
    CreateOrganizationRequest,
    CreateOrganizationResponse,
)


# TEST 1: Valid organization request
def test_create_organization_request_valid():

    request = CreateOrganizationRequest(
        name="Acme Corporation",
    )

    assert request.name == "Acme Corporation"


# TEST 2: Missing organization name
def test_create_organization_request_missing_name():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest()


# TEST 3: Empty organization name
def test_create_organization_request_empty_name():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="",
        )


# TEST 4: Whitespace-only organization name
def test_create_organization_request_whitespace_name():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="     ",
        )


# TEST 5: Organization name exceeds maximum length
def test_create_organization_request_long_name():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="A" * 151,
        )


# TEST 6: Maximum organization name length accepted
def test_create_organization_request_maximum_name_length():

    request = CreateOrganizationRequest(
        name="A" * 150,
    )

    assert len(request.name) == 150


# TEST 7: Organization name is stripped
def test_create_organization_request_strips_name():

    request = CreateOrganizationRequest(
        name="  Acme Corporation  ",
    )

    assert request.name == "Acme Corporation"


# TEST 8: Unexpected user_id rejected
def test_create_organization_request_rejects_user_id():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="Acme Corporation",
            user_id=str(uuid4()),
        )


# TEST 9: Unexpected role rejected
def test_create_organization_request_rejects_role():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="Acme Corporation",
            role="owner",
        )


# TEST 10: Unexpected slug rejected
def test_create_organization_request_rejects_slug():

    with pytest.raises(ValidationError):
        CreateOrganizationRequest(
            name="Acme Corporation",
            slug="acme-corporation",
        )


# TEST 11: Valid organization response
def test_create_organization_response_valid():

    organization_id = uuid4()

    response = CreateOrganizationResponse(
        id=organization_id,
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=MembershipRole.OWNER,
    )

    assert response.id == organization_id
    assert response.name == "Acme Corporation"
    assert response.slug == "acme-corporation"
    assert response.status == "active"
    assert response.role == MembershipRole.OWNER


# TEST 12: Response role serialization
def test_create_organization_response_role_serialization():

    response = CreateOrganizationResponse(
        id=uuid4(),
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=MembershipRole.OWNER,
    )

    assert response.model_dump(mode="json")["role"] == "owner"


# TEST 13: Response UUID serialization
def test_create_organization_response_uuid_serialization():

    organization_id = uuid4()

    response = CreateOrganizationResponse(
        id=organization_id,
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=MembershipRole.OWNER,
    )

    serialized = response.model_dump(mode="json")

    assert serialized["id"] == str(organization_id)


# TEST 14: Invalid response role rejected
def test_create_organization_response_invalid_role():

    with pytest.raises(ValidationError):
        CreateOrganizationResponse(
            id=uuid4(),
            name="Acme Corporation",
            slug="acme-corporation",
            status="active",
            role="super_admin",
        )
