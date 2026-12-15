from collections.abc import Callable
from datetime import datetime, timezone
from math import ceil

from app.modules.identity_organization.application.dto.invitation_dto import (
    InvitationInviterOutput,
    ListPendingInvitationsOutput,
    PendingInvitationOutput,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


class ListPendingInvitations:
    """
    Retrieves paginated pending invitations belonging to
    a validated organization context.

    Responsibilities:
        - Retrieve valid pending invitations.
        - Apply database-level pagination.
        - Retrieve the total pending invitation count.
        - Bulk retrieve inviter memberships.
        - Bulk retrieve inviter users.
        - Combine invitation and inviter information.
        - Calculate pagination metadata.

    Expired, accepted and revoked invitations are excluded
    by the invitation repository.

    Organization isolation is enforced through the
    validated OrganizationContext.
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
        now: datetime | None = None,
    ) -> ListPendingInvitationsOutput:

        # 1. Validate pagination parameters.
        if page < 1:
            raise ValueError("Page must be greater than or equal to 1.")

        if not 1 <= page_size <= self.MAX_PAGE_SIZE:
            raise ValueError("Page size must be between 1 and 100.")

        # 2. Resolve current timestamp.
        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError(
                "Pending invitation listing timestamp must be timezone-aware."
            )

        # 3. Get organization ID from validated context.
        organization_id = context.organization_id

        # 4. Calculate database offset.
        offset = (page - 1) * page_size

        # 5. Retrieve invitations and associated records.
        with self._unit_of_work_factory() as uow:
            invitations = uow.invitations.get_pending_page_by_organization(
                organization_id=organization_id,
                now=now,
                offset=offset,
                limit=page_size,
            )

            total_items = uow.invitations.count_pending_by_organization(
                organization_id=organization_id,
                now=now,
            )

            # 6. Collect unique inviter membership IDs.
            inviter_membership_ids = list(
                {invitation.invited_by_membership_id for invitation in invitations}
            )

            # 7. Retrieve inviter memberships in bulk.
            inviter_memberships = uow.memberships.get_by_ids_for_organization(
                membership_ids=inviter_membership_ids,
                organization_id=organization_id,
            )

            inviter_memberships_by_id = {
                membership.id: membership for membership in inviter_memberships
            }

            # 8. Collect unique inviter user IDs.
            inviter_user_ids = list(
                {membership.user_id for membership in inviter_memberships}
            )

            # 9. Retrieve inviter users in bulk.
            inviter_users = uow.users.get_by_ids(inviter_user_ids)

            inviter_users_by_id = {user.id: user for user in inviter_users}

            # 10. Combine invitation and inviter information.
            items = []

            for invitation in invitations:
                inviter_membership = inviter_memberships_by_id.get(
                    invitation.invited_by_membership_id
                )

                inviter_user = (
                    inviter_users_by_id.get(inviter_membership.user_id)
                    if inviter_membership is not None
                    else None
                )

                inviter = None

                if inviter_user is not None:
                    inviter = InvitationInviterOutput(
                        user_id=inviter_user.id,
                        full_name=inviter_user.full_name,
                        email=inviter_user.email.value,
                    )

                items.append(
                    PendingInvitationOutput(
                        invitation_id=invitation.id,
                        invited_email=invitation.invited_email.value,
                        assigned_role=invitation.assigned_role,
                        status=invitation.status,
                        invited_by=inviter,
                        created_at=invitation.created_at,
                        expires_at=invitation.expires_at,
                    )
                )

        # 11. Calculate pagination metadata.
        total_pages = ceil(total_items / page_size) if total_items > 0 else 0

        # 12. Return application output.
        return ListPendingInvitationsOutput(
            items=items,
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
