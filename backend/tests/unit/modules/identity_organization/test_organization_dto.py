from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.organization_dto import (
    CreateOrganizationInput,
    CreateOrganizationOutput,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


# TEST 1: Valid CreateOrganizationInput
def test_create_organization_input():

    data = CreateOrganizationInput(
        name="Acme Corporation",
    )

    assert data.name == "Acme Corporation"


# TEST 2: CreateOrganizationInput is immutable
def test_create_organization_input_is_immutable():

    data = CreateOrganizationInput(
        name="Acme Corporation",
    )

    with pytest.raises(FrozenInstanceError):
        data.name = "Another Corporation"


# TEST 3: Valid CreateOrganizationOutput
def test_create_organization_output():

    organization_id = uuid4()

    result = CreateOrganizationOutput(
        id=organization_id,
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=MembershipRole.OWNER,
    )

    assert result.id == organization_id
    assert result.name == "Acme Corporation"
    assert result.slug == "acme-corporation"
    assert result.status == "active"
    assert result.role == MembershipRole.OWNER


# TEST 4: Output preserves UUID
def test_create_organization_output_uuid():

    organization_id = uuid4()

    result = CreateOrganizationOutput(
        id=organization_id,
        name="Docket Technologies",
        slug="docket-technologies",
        status="active",
        role=MembershipRole.OWNER,
    )

    assert result.id == organization_id
    assert isinstance(result.id, type(organization_id))


# TEST 5: Output preserves membership role
@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_create_organization_output_role(role):

    result = CreateOrganizationOutput(
        id=uuid4(),
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=role,
    )

    assert result.role == role
    assert isinstance(result.role, MembershipRole)


# TEST 6: CreateOrganizationOutput is immutable
def test_create_organization_output_is_immutable():

    result = CreateOrganizationOutput(
        id=uuid4(),
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        role=MembershipRole.OWNER,
    )

    with pytest.raises(FrozenInstanceError):
        result.name = "Another Corporation"
