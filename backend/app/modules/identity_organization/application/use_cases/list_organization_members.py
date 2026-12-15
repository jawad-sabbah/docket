from collections.abc import Callable
from math import ceil

from app.modules.identity_organization.application.dto.organization_member_dto import (
    ListOrganizationMembersOutput,
    OrganizationMemberOutput,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


class ListOrganizationMembers:
    """
    Retrieves paginated members belonging to a validated organization context.

    Responsibilities:
        - Retrieve organization memberships.
        - Apply database-level pagination.
        - Retrieve the total membership count.
        - Bulk retrieve associated users.
        - Combine membership and user information.
        - Calculate pagination metadata.

    Organization isolation is enforced by using the organization ID
    from the validated OrganizationContext.
    """

    DEFAULT_PAGE = 1
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
    ):

        self._unit_of_work_factory = unit_of_work_factory

    def execute(
        self,
        *,
        context: OrganizationContext,
        page: int = DEFAULT_PAGE,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> ListOrganizationMembersOutput:

        # 1. Validate pagination parameters.
        if page < 1:
            raise ValueError("Page must be greater than or equal to 1.")

        if not 1 <= page_size <= self.MAX_PAGE_SIZE:
            raise ValueError("Page size must be between 1 and 100.")

        # 2. Get organization ID from validated context.
        organization_id = context.organization_id

        # 3. Calculate database offset.
        offset = (page - 1) * page_size

        # 4. Retrieve memberships and associated users.
        with self._unit_of_work_factory() as uow:
            memberships = uow.memberships.get_page_by_organization(
                organization_id=organization_id,
                offset=offset,
                limit=page_size,
            )

            total_items = uow.memberships.count_by_organization(
                organization_id=organization_id,
            )

            # 5. Collect user IDs from retrieved memberships.
            user_ids = [membership.user_id for membership in memberships]

            # 6. Retrieve all associated users in one query.
            users = uow.users.get_by_ids(user_ids)

            # 7. Build a dictionary for efficient user lookup.
            users_by_id = {user.id: user for user in users}

            # 8. Combine membership and user information.
            items = []

            for membership in memberships:
                user = users_by_id.get(membership.user_id)

                if user is None:
                    raise RuntimeError(
                        "A membership references a user that could not be found."
                    )

                items.append(
                    OrganizationMemberOutput(
                        membership_id=membership.id,
                        user_id=user.id,
                        full_name=user.full_name,
                        email=user.email.value,
                        role=membership.role,
                        status=membership.status,
                        joined_at=membership.created_at,
                    )
                )

        # 9. Calculate pagination metadata.
        total_pages = ceil(total_items / page_size) if total_items > 0 else 0

        # 10. Return application output.
        return ListOrganizationMembersOutput(
            items=items,
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
