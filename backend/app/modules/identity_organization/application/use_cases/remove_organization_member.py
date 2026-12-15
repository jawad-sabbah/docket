from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.application.dto.organization_member_dto import (
    RemoveOrganizationMemberOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.exceptions import (
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotFoundError,
)
from app.modules.identity_organization.domain.services.membership_management_policy import (
    MembershipManagementPolicy,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


class RemoveOrganizationMember:
    """
    Removes a member from the current organization.

    Removal deactivates the membership without deleting
    the global user account or membership history.

    Responsibilities:
        - Validate organization context.
        - Validate removal timestamp.
        - Lock the organization.
        - Refresh and validate the acting user's membership.
        - Verify MANAGE_WORKSPACE permission.
        - Retrieve and lock the target membership.
        - Enforce membership state rules.
        - Enforce last active Owner protection.
        - Deactivate the target membership.
        - Persist the change transactionally.
        - Return audit-ready removal information.
    """

    def __init__(
        self,
        *,
        unit_of_work_factory: Callable[[], UnitOfWork],
        permission_checker: CheckPermission,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._permission_checker = permission_checker

    def execute(
        self,
        *,
        membership_id: UUID,
        context: OrganizationContext,
        now: datetime,
    ) -> RemoveOrganizationMemberOutput:

        # ----------------------------------------------------
        # 1. Validate organization context.
        # ----------------------------------------------------

        if not isinstance(context, OrganizationContext):
            raise InvalidOrganizationContextError(
                "A valid organization context is required."
            )

        # ----------------------------------------------------
        # 2. Validate removal timestamp.
        # ----------------------------------------------------

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Membership removal timestamp must be timezone-aware.")

        # ----------------------------------------------------
        # 3. Validate membership identifier.
        # ----------------------------------------------------

        if not isinstance(membership_id, UUID):
            raise MembershipNotFoundError("Organization membership not found.")

        # ----------------------------------------------------
        # 4. Begin transactional membership removal.
        # ----------------------------------------------------

        with self._unit_of_work_factory() as uow:
            # ------------------------------------------------
            # 5. Lock organization first.
            #
            # This serializes membership modifications within
            # the organization on PostgreSQL.
            # ------------------------------------------------

            organization = uow.organizations.get_by_id_for_update(
                context.organization_id
            )

            if organization is None or organization.status != "active":
                raise InvalidOrganizationContextError(
                    "The organization is unavailable."
                )

            # ------------------------------------------------
            # 6. Retrieve and lock acting user's membership.
            # ------------------------------------------------

            actor_membership = uow.memberships.get_by_id_for_update(
                membership_id=context.membership_id,
                organization_id=context.organization_id,
            )

            if (
                actor_membership is None
                or actor_membership.user_id != context.user_id
                or actor_membership.status != "active"
            ):
                raise InvalidOrganizationContextError(
                    "The acting user's organization membership is invalid."
                )

            # ------------------------------------------------
            # 7. Build fresh organization context.
            # ------------------------------------------------

            current_context = OrganizationContext(
                user_id=actor_membership.user_id,
                organization_id=actor_membership.organization_id,
                membership_id=actor_membership.id,
                role=actor_membership.role,
            )

            # ------------------------------------------------
            # 8. Check current workspace management permission.
            # ------------------------------------------------

            can_manage_workspace = self._permission_checker.execute(
                context=current_context,
                permission=Permission.MANAGE_WORKSPACE,
            )

            if not can_manage_workspace:
                raise MembershipPermissionDeniedError(
                    "You do not have permission to remove organization members."
                )

            # ------------------------------------------------
            # 9. Retrieve and lock target membership.
            # ------------------------------------------------

            membership = uow.memberships.get_by_id_for_update(
                membership_id=membership_id,
                organization_id=context.organization_id,
            )

            if membership is None:
                raise MembershipNotFoundError("Organization membership not found.")

            # ------------------------------------------------
            # 10. Validate target membership state.
            # ------------------------------------------------

            if membership.status == "inactive":
                raise MembershipAlreadyInactiveError(
                    "This organization membership is already inactive."
                )

            if membership.status != "active":
                raise MembershipNotActiveError(
                    "Only active memberships can be removed."
                )

            # ------------------------------------------------
            # 11. Preserve previous membership information.
            # ------------------------------------------------

            previous_role = membership.role

            previous_status = membership.status

            # ------------------------------------------------
            # 12. Protect organization Owners.
            # ------------------------------------------------

            if membership.role == MembershipRole.OWNER:
                active_owner_count = (
                    uow.memberships.count_active_owners_by_organization(
                        context.organization_id
                    )
                )

                MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
                    actor_role=current_context.role,
                    target_role=membership.role,
                    active_owner_count=active_owner_count,
                )

            # ------------------------------------------------
            # 13. Deactivate membership.
            # ------------------------------------------------

            membership.deactivate(now=now)

            # ------------------------------------------------
            # 14. Persist organization-scoped update.
            # ------------------------------------------------

            uow.memberships.update_for_organization(
                membership=membership,
                organization_id=context.organization_id,
            )

            # ------------------------------------------------
            # 15. Commit transaction.
            # ------------------------------------------------

            uow.commit()

            # ------------------------------------------------
            # 16. Build audit-ready output.
            # ------------------------------------------------

            result = RemoveOrganizationMemberOutput(
                acting_user_id=current_context.user_id,
                organization_id=current_context.organization_id,
                membership_id=membership.id,
                previous_role=previous_role,
                previous_status=previous_status,
                new_status=membership.status,
                removed_at=membership.updated_at,
            )

        return result
