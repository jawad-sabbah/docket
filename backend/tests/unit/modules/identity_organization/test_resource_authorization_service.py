from dataclasses import replace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    ResourceNotFoundError,
    ResourcePermissionDeniedError,
)
from app.modules.identity_organization.application.interfaces.resource_ownership_reader import (
    ResourceOwnershipReader,
)
from app.modules.identity_organization.application.services.resource_authorization_service import (
    ResourceAuthorizationService,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_ownership import (
    ResourceOwnership,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)


@pytest.fixture
def context():
    return OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.OWNER,
    )


@pytest.fixture
def service():
    return ResourceAuthorizationService(
        check_permission=CheckPermission(
            authorization_service=AuthorizationService(),
        ),
    )


@pytest.fixture
def ownership(context):
    return ResourceOwnership(
        resource_type=ResourceType.DOCUMENT,
        resource_id=uuid4(),
        organization_id=context.organization_id,
    )


@pytest.fixture
def reader(ownership):
    reader = Mock(spec=ResourceOwnershipReader)
    reader.get_ownership.return_value = ownership

    return reader


# TEST 1: Authorized resource access
def test_authorized_resource_access(service, context, ownership, reader):
    result = service.authorize_existing(
        context=context,
        resource_type=ResourceType.DOCUMENT,
        action=ResourceAction.VIEW,
        resource_id=ownership.resource_id,
        ownership_reader=reader,
    )

    assert result == ownership

    reader.get_ownership.assert_called_once_with(
        resource_type=ResourceType.DOCUMENT,
        resource_id=ownership.resource_id,
        organization_id=context.organization_id,
    )


# TEST 2: Insufficient permissions
def test_insufficient_permissions(service, context, ownership, reader):
    context = replace(
        context,
        role=MembershipRole.VIEWER,
    )

    with pytest.raises(ResourcePermissionDeniedError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.UPDATE,
            resource_id=ownership.resource_id,
            ownership_reader=reader,
        )

    reader.get_ownership.assert_not_called()


# TEST 3: Cross-organization access
def test_cross_organization_access(service, context, ownership, reader):
    reader.get_ownership.return_value = replace(
        ownership,
        organization_id=uuid4(),
    )

    with pytest.raises(ResourceNotFoundError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=ownership.resource_id,
            ownership_reader=reader,
        )


# TEST 4: Resource does not exist
def test_missing_resource(service, context, reader):
    reader.get_ownership.return_value = None

    with pytest.raises(ResourceNotFoundError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=uuid4(),
            ownership_reader=reader,
        )


# TEST 5: Mismatched resource identity
@pytest.mark.parametrize(
    "field, value",
    [
        ("resource_id", uuid4()),
        ("resource_type", ResourceType.INVOICE),
    ],
)
def test_mismatched_resource(service, context, ownership, reader, field, value):
    reader.get_ownership.return_value = replace(
        ownership,
        **{field: value},
    )

    with pytest.raises(ResourceNotFoundError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=ownership.resource_id,
            ownership_reader=reader,
        )


# TEST 6: Invalid resource identifier
@pytest.mark.parametrize("resource_id", [None, "invalid"])
def test_invalid_resource_id(service, context, reader, resource_id):
    with pytest.raises(ResourceNotFoundError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=resource_id,
            ownership_reader=reader,
        )

    reader.get_ownership.assert_not_called()


# TEST 7: Invalid organization context
@pytest.mark.parametrize(
    "changes",
    [
        {"organization_id": None},
        {"organization_id": "invalid"},
        {"user_id": None},
        {"membership_id": None},
        {"role": "owner"},
    ],
)
def test_invalid_context(service, context, reader, changes):
    context = replace(context, **changes)

    with pytest.raises(ResourcePermissionDeniedError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=uuid4(),
            ownership_reader=reader,
        )

    reader.get_ownership.assert_not_called()


# TEST 8: Missing organization context
def test_missing_context(service, reader):
    with pytest.raises(ResourcePermissionDeniedError):
        service.authorize_existing(
            context=None,
            resource_type=ResourceType.DOCUMENT,
            action=ResourceAction.VIEW,
            resource_id=uuid4(),
            ownership_reader=reader,
        )

    reader.get_ownership.assert_not_called()


# TEST 9: Unsupported resource actions
@pytest.mark.parametrize(
    "action",
    [
        ResourceAction.DELETE,
        ResourceAction.ARCHIVE,
        ResourceAction.CREATE,
        None,
        "view",
    ],
)
def test_unsupported_action(service, context, reader, action):
    with pytest.raises(ResourcePermissionDeniedError):
        service.authorize_existing(
            context=context,
            resource_type=ResourceType.DOCUMENT,
            action=action,
            resource_id=uuid4(),
            ownership_reader=reader,
        )

    reader.get_ownership.assert_not_called()


# TEST 10: Document creation permissions
@pytest.mark.parametrize(
    "role, allowed",
    [
        (MembershipRole.OWNER, True),
        (MembershipRole.ADMINISTRATOR, True),
        (MembershipRole.EDITOR, True),
        (MembershipRole.CONTRIBUTOR, True),
        (MembershipRole.VIEWER, False),
    ],
)
def test_document_creation(service, context, role, allowed):
    context = replace(context, role=role)

    if allowed:
        service.authorize_creation(
            context=context,
            resource_type=ResourceType.DOCUMENT,
        )
    else:
        with pytest.raises(ResourcePermissionDeniedError):
            service.authorize_creation(
                context=context,
                resource_type=ResourceType.DOCUMENT,
            )


# TEST 11: Unsupported resource creation
def test_unsupported_resource_creation(service, context):
    with pytest.raises(ResourcePermissionDeniedError):
        service.authorize_creation(
            context=context,
            resource_type=ResourceType.INVOICE,
        )
