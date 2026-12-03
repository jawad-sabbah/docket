from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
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


class RevokeInvitation:
    """
    Revokes a pending invitation belonging to the current organization.

    Organization ownership is obtained from the validated
    OrganizationContext.

    The invitation row is locked before its lifecycle state changes.
    """

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
    ):
        self._unit_of_work_factory = unit_of_work_factory

    def execute(
        self,
        *,
        invitation_id: UUID,
        context: OrganizationContext,
        now: datetime,
    ) -> Invitation:

        with self._unit_of_work_factory() as uow:
            # 1. Retrieve and lock the invitation within the
            # validated organization.
            invitation = uow.invitations.get_by_id_for_organization_for_update(
                invitation_id=invitation_id,
                organization_id=context.organization_id,
            )

            if invitation is None:
                raise InvitationNotFoundError("Invitation not found.")

            # 2. If a pending invitation has expired, persist
            # its EXPIRED status instead of revoking it.
            if (
                invitation.status == InvitationStatus.PENDING
                and now >= invitation.expires_at
            ):
                invitation.expire(now)

                uow.invitations.update(invitation)
                uow.commit()

                raise InvitationExpiredError("Invitation has expired.")

            # 3. Apply the domain revocation rule.
            invitation.revoke(now)

            # 4. Persist the change.
            uow.invitations.update(invitation)
            uow.commit()

            return invitation
