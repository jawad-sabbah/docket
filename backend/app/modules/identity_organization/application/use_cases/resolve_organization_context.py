from collections.abc import Callable
from uuid import UUID

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


class ResolveOrganizationContext:
    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
    ):
        self._unit_of_work_factory = unit_of_work_factory

    def execute(
        self,
        *,
        user_id: UUID,
        organization_id: UUID,
    ) -> OrganizationContext:

        with self._unit_of_work_factory() as uow:
            # 1. Retrieve user
            user = uow.users.get_by_id(user_id)

            if user is None:
                raise InvalidOrganizationContextError(
                    "Organization access is unavailable."
                )

            # 2. Retrieve organization
            organization = uow.organizations.get_by_id(organization_id)

            if organization is None:
                raise InvalidOrganizationContextError(
                    "Organization access is unavailable."
                )

            # 3. Retrieve membership
            membership = uow.memberships.get_by_user_and_organization(
                user_id,
                organization_id,
            )

            # 4. Validate membership
            if membership is None:
                raise InvalidOrganizationContextError(
                    "Organization access is unavailable."
                )

            # 5. Validate membership ownership
            if (
                membership.user_id != user_id
                or membership.organization_id != organization_id
            ):
                raise InvalidOrganizationContextError(
                    "Organization access is unavailable."
                )

            # 6. Validate membership status
            if membership.status != "active":
                raise InvalidOrganizationContextError(
                    "Organization access is unavailable."
                )

            # 7. Return validated organization context
            return OrganizationContext(
                user_id=user.id,
                organization_id=organization.id,
                membership_id=membership.id,
                role=membership.role,
            )
