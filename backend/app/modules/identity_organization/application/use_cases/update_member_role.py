from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.application.dto.organization_member_dto import (
    UpdateMemberRoleOutput,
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
    InvalidMembershipRoleError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OwnerRoleAssignmentNotAllowedError,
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


class UpdateMemberRole:
    """
    Updates the role of an active organization membership.

    Responsibilities:
        - Validate organization context.
        - Validate the requested role.
        - Verify role-assignment permission.
        - Lock the organization and relevant memberships.
        - Refresh the acting user's membership and role.
        - Enforce Owner modification safeguards.
        - Update membership within the current organization.
        - Persist the change transactionally.
        - Return audit-ready modification information.

    OWNER cannot be assigned through this operation.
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
        new_role: MembershipRole,
        context: OrganizationContext,
        now: datetime,
    ) -> UpdateMemberRoleOutput:

        # ----------------------------------------------------
        # 1. Validate organization context.
        # ----------------------------------------------------

        if not isinstance(context, OrganizationContext):
            raise InvalidOrganizationContextError(
                "A valid organization context is required."
            )

        # ----------------------------------------------------
        # 2. Validate timestamp.
        # ----------------------------------------------------

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Membership role update timestamp must be timezone-aware.")

        # ----------------------------------------------------
        # 3. Validate requested role.
        # ----------------------------------------------------

        if not isinstance(new_role, MembershipRole):
            try:
                new_role = MembershipRole(new_role)

            except (ValueError, TypeError) as exc:
                raise InvalidMembershipRoleError(
                    "The requested membership role is invalid."
                ) from exc

        # ----------------------------------------------------
        # 4. Prevent generic Owner assignment.
        # ----------------------------------------------------

        if new_role == MembershipRole.OWNER:
            raise OwnerRoleAssignmentNotAllowedError(
                "The OWNER role cannot be assigned through "
                "the generic role update operation."
            )

        # ----------------------------------------------------
        # 5. Begin transactional membership modification.
        # ----------------------------------------------------

        with self._unit_of_work_factory() as uow:
            # 6. Lock the organization first.
            #
            # This serializes membership modifications within
            # the same organization on PostgreSQL.

            organization = uow.organizations.get_by_id_for_update(
                context.organization_id
            )

            if organization is None or organization.status != "active":
                raise InvalidOrganizationContextError(
                    "The organization is unavailable."
                )

            # ------------------------------------------------
            # 7. Retrieve and lock the acting user's membership.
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
            # 8. Build a fresh organization context.
            # ------------------------------------------------

            current_context = OrganizationContext(
                user_id=actor_membership.user_id,
                organization_id=actor_membership.organization_id,
                membership_id=actor_membership.id,
                role=actor_membership.role,
            )

            # ------------------------------------------------
            # 9. Check current role-assignment permission.
            # ------------------------------------------------

            can_assign_roles = self._permission_checker.execute(
                context=current_context,
                permission=Permission.ASSIGN_ROLES,
            )

            if not can_assign_roles:
                raise MembershipPermissionDeniedError(
                    "You do not have permission to modify member roles."
                )

            # ------------------------------------------------
            # 10. Retrieve and lock target membership.
            # ------------------------------------------------

            membership = uow.memberships.get_by_id_for_update(
                membership_id=membership_id,
                organization_id=context.organization_id,
            )

            if membership is None:
                raise MembershipNotFoundError("Organization membership not found.")

            # ------------------------------------------------
            # 11. Validate target membership state.
            # ------------------------------------------------

            if membership.status != "active":
                raise MembershipNotActiveError(
                    "Only active memberships can have their roles changed."
                )

            # ------------------------------------------------
            # 12. Preserve previous role for audit information.
            # ------------------------------------------------

            previous_role = membership.role

            # ------------------------------------------------
            # 13. Enforce Owner modification safeguards.
            # ------------------------------------------------

            if previous_role == MembershipRole.OWNER:
                active_owner_count = (
                    uow.memberships.count_active_owners_by_organization(
                        context.organization_id
                    )
                )

                MembershipManagementPolicy.ensure_owner_membership_can_be_modified(
                    actor_role=current_context.role,
                    target_role=previous_role,
                    active_owner_count=active_owner_count,
                )

            # ------------------------------------------------
            # 14. Apply domain role-change rules.
            # ------------------------------------------------

            membership.change_role(
                new_role=new_role,
                now=now,
            )

            # ------------------------------------------------
            # 15. Persist organization-scoped update.
            # ------------------------------------------------

            uow.memberships.update_for_organization(
                membership=membership,
                organization_id=context.organization_id,
            )

            # ------------------------------------------------
            # 16. Commit transaction.
            # ------------------------------------------------

            uow.commit()

            # ------------------------------------------------
            # 17. Build audit-ready output.
            # ------------------------------------------------

            result = UpdateMemberRoleOutput(
                acting_user_id=current_context.user_id,
                organization_id=current_context.organization_id,
                membership_id=membership.id,
                previous_role=previous_role,
                new_role=membership.role,
                modified_at=membership.updated_at,
            )

        return result
