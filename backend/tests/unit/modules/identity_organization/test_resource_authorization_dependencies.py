from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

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
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    get_resource_authorization_service,
    require_resource_creation,
    require_resource_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_organization_context,
)


# TEST 1: Dependency provider
def test_resource_authorization_service_provider():

    check_permission = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    service = get_resource_authorization_service(
        check_permission=check_permission,
    )

    assert isinstance(
        service,
        ResourceAuthorizationService,
    )

    assert service._check_permission is check_permission


# Test application fixture
@pytest.fixture
def api():

    context = OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.OWNER,
    )

    ownership = ResourceOwnership(
        resource_type=ResourceType.DOCUMENT,
        resource_id=uuid4(),
        organization_id=context.organization_id,
    )

    service = Mock(spec=ResourceAuthorizationService)

    service.authorize_existing.return_value = ownership

    reader = Mock(spec=ResourceOwnershipReader)

    application = FastAPI()

    application.dependency_overrides[get_organization_context] = lambda: context

    application.dependency_overrides[get_resource_authorization_service] = lambda: (
        service
    )

    def provide_reader():
        return reader

    @application.get("/documents/{resource_id}")
    def get_document(
        authorized: ResourceOwnership = Depends(
            require_resource_permission(
                ResourceType.DOCUMENT,
                ResourceAction.VIEW,
                ownership_reader_provider=provide_reader,
            )
        ),
    ):
        return {
            "resource_id": str(authorized.resource_id),
        }

    @application.post("/documents")
    def create_document(
        authorized: OrganizationContext = Depends(
            require_resource_creation(
                ResourceType.DOCUMENT,
            )
        ),
    ):
        return {
            "organization_id": str(authorized.organization_id),
        }

    with TestClient(application) as client:
        yield client, context, ownership, service, reader


# TEST 2: Successful existing-resource authorization
def test_existing_resource_authorization(api):

    client, context, ownership, service, reader = api

    response = client.get(f"/documents/{ownership.resource_id}")

    assert response.status_code == 200

    assert response.json() == {
        "resource_id": str(ownership.resource_id),
    }

    service.authorize_existing.assert_called_once_with(
        context=context,
        resource_type=ResourceType.DOCUMENT,
        action=ResourceAction.VIEW,
        resource_id=ownership.resource_id,
        ownership_reader=reader,
    )


# TEST 3: Successful resource creation authorization
def test_resource_creation_authorization(api):

    client, context, _, service, _ = api

    response = client.post("/documents")

    assert response.status_code == 200

    assert response.json() == {
        "organization_id": str(context.organization_id),
    }

    service.authorize_creation.assert_called_once_with(
        context=context,
        resource_type=ResourceType.DOCUMENT,
    )

    service.authorize_existing.assert_not_called()


# TEST 4: Safe error responses
@pytest.mark.parametrize(
    "error, expected_status, expected_detail",
    [
        (
            ResourcePermissionDeniedError,
            403,
            "Insufficient permissions.",
        ),
        (
            ResourceNotFoundError,
            404,
            "Resource not found.",
        ),
    ],
)
def test_existing_resource_errors(
    api,
    error,
    expected_status,
    expected_detail,
):

    client, _, ownership, service, _ = api

    service.authorize_existing.side_effect = error("Private authorization information")

    response = client.get(f"/documents/{ownership.resource_id}")

    assert response.status_code == expected_status

    assert response.json() == {
        "detail": expected_detail,
    }


# TEST 5: Resource creation permission denied
def test_resource_creation_permission_denied(api):

    client, _, _, service, _ = api

    service.authorize_creation.side_effect = ResourcePermissionDeniedError(
        "Private authorization information"
    )

    response = client.post("/documents")

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Insufficient permissions.",
    }


# TEST 6: Invalid resource ID
def test_invalid_resource_id(api):

    client, _, _, service, _ = api

    response = client.get("/documents/invalid-uuid")

    assert response.status_code == 422

    service.authorize_existing.assert_not_called()
