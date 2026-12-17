from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)

_REQUIRED_PERMISSIONS = {
    (ResourceType.DOCUMENT, ResourceAction.VIEW): Permission.VIEW_DOCUMENT,
    (ResourceType.DOCUMENT, ResourceAction.CREATE): Permission.UPLOAD_DOCUMENT,
    (ResourceType.DOCUMENT, ResourceAction.UPDATE): Permission.UPDATE_DOCUMENT,
    (ResourceType.INVOICE, ResourceAction.REVIEW): Permission.REVIEW_INVOICE,
    (ResourceType.INVOICE, ResourceAction.VERIFY): Permission.VERIFY_INVOICE,
}


def required_resource_permission(
    *,
    resource_type: ResourceType,
    action: ResourceAction,
) -> Permission | None:

    if not isinstance(resource_type, ResourceType):
        return None

    if not isinstance(action, ResourceAction):
        return None

    return _REQUIRED_PERMISSIONS.get((resource_type, action))
