import pytest

from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


@pytest.mark.parametrize("value", ["document", "invoice"])
def test_valid_resource_type(value):
    assert ResourceType(value).value == value


@pytest.mark.parametrize(
    "value",
    [
        "view",
        "create",
        "update",
        "delete",
        "archive",
        "review",
        "verify",
    ],
)
def test_valid_resource_action(value):
    assert ResourceAction(value).value == value


def test_invalid_resource_type():
    with pytest.raises(ValueError):
        ResourceType("unknown")


def test_invalid_resource_action():
    with pytest.raises(ValueError):
        ResourceAction("unknown")
