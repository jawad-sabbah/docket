from collections.abc import Callable
from uuid import UUID

from app.modules.identity_organization.application.dto.organization_member_dto import (
    OrganizationMemberOutput,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


class GetOrganizationMember:
    """
    Retrieves an individual member belonging to a validated organization.

    Responsibilities:
        - Retrieve membership using its ID and organization ID.
        - Prevent cross-organization membership access.
        - Retrieve the associated user.
        - Combine membership and user information.
        - Return a safe application DTO.

    Both active and inactive memberships can be retrieved.
    """

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
    ):

        self._unit_of_work_factory = unit_of_work_factory

    def execute(
        self,
        *,
        context: OrganizationContext,
        membership_id: UUID,
    ) -> OrganizationMemberOutput | None:

        # 1. Retrieve membership within the validated organization.
        with self._unit_of_work_factory() as uow:
            membership = uow.memberships.get_by_id_for_organization(
                membership_id=membership_id,
                organization_id=context.organization_id,
            )

            # 2. Membership not found or belongs to another organization.
            if membership is None:
                return None

            # 3. Retrieve the associated user.
            user = uow.users.get_by_id(membership.user_id)

            # 4. Validate the membership-user relationship.
            if user is None:
                raise RuntimeError(
                    "A membership references a user that could not be found."
                )

            # 5. Build the application output.
            return OrganizationMemberOutput(
                membership_id=membership.id,
                user_id=user.id,
                full_name=user.full_name,
                email=user.email.value,
                role=membership.role,
                status=membership.status,
                joined_at=membership.created_at,
            )
