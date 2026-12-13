from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    InvitationPermissionDeniedError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationExpiredError,
    InvitationNotFoundError,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)


class RevokeInvitation:
    """
    Revokes a pending invitation belonging to the current organization.

    Responsibilities:
        - Validate organization context.
        - Verify invitation-management permission.
        - Retrieve and lock the invitation within the organization.
        - Validate invitation lifecycle state.
        - Persist revocation transactionally.

    Does not delete the invitation record.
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
        invitation_id: UUID,
        context: OrganizationContext,
        now: datetime,
    ) -> Invitation:

        # 1. Validate organization context.
        if not isinstance(context, OrganizationContext):
            raise InvalidOrganizationContextError(
                "A valid organization context is required."
            )

        # 2. Validate timestamp.
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Invitation revocation timestamp must be timezone-aware.")

        # 3. Validate invitation-management permission.
        can_invite = self._permission_checker.execute(
            context=context,
            permission=Permission.INVITE_MEMBERS,
        )

        if not can_invite:
            raise InvitationPermissionDeniedError(
                "Insufficient permissions to revoke invitations."
            )

        # 4. Retrieve and lock invitation.
        with self._unit_of_work_factory() as uow:
            invitation = uow.invitations.get_by_id_for_organization_for_update(
                invitation_id=invitation_id,
                organization_id=context.organization_id,
            )

            if invitation is None:
                raise InvitationNotFoundError("Invitation not found.")

            # 5. Detect expiration before revocation.
            if (
                invitation.status == InvitationStatus.PENDING
                and now >= invitation.expires_at
            ):
                invitation.expire(now)

                uow.invitations.update(invitation)

                uow.commit()

                raise InvitationExpiredError("Invitation has expired.")

            # 6. Apply domain revocation rules.
            invitation.revoke(now)

            # 7. Persist the change.
            uow.invitations.update(invitation)

            uow.commit()

            return invitation
