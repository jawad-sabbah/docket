from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.value_objects.resource.resource_ownership import (
    ResourceOwnership,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


@pytest.fixture
def identity():
    return {
        "resource_type": ResourceType.DOCUMENT,
        "resource_id": uuid4(),
        "organization_id": uuid4(),
    }


@pytest.mark.parametrize("resource_type", list(ResourceType))
def test_matches_exact_resource_in_organization(identity, resource_type):
    identity["resource_type"] = resource_type
    ownership = ResourceOwnership(**identity)

    assert ownership.matches(**identity)


@pytest.mark.parametrize(
    "field, value",
    [
        ("organization_id", uuid4()),
        ("resource_id", uuid4()),
        ("resource_type", ResourceType.INVOICE),
        ("resource_type", "document"),
    ],
)
def test_rejects_mismatched_lookup(identity, field, value):
    ownership = ResourceOwnership(**identity)

    assert not ownership.matches(**{**identity, field: value})


@pytest.mark.parametrize(
    "field, value",
    [
        ("organization_id", None),
        ("organization_id", "invalid"),
        ("resource_id", None),
        ("resource_id", "invalid"),
        ("resource_type", None),
        ("resource_type", "document"),
    ],
)
def test_invalid_ownership_data_is_rejected(identity, field, value):
    with pytest.raises(ValueError):
        ResourceOwnership(**{**identity, field: value})


def test_ownership_is_immutable(identity):
    ownership = ResourceOwnership(**identity)

    with pytest.raises(FrozenInstanceError):
        ownership.organization_id = uuid4()
