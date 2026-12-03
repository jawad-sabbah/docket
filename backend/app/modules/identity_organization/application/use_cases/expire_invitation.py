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
    InvitationNotFoundError,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)


class ExpireInvitation:
    """
    Marks an expired pending invitation as EXPIRED.

    Intended for trusted internal lifecycle processing.

    The invitation must match both its ID and organization ID.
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
        organization_id: UUID,
        now: datetime,
    ) -> Invitation:

        with self._unit_of_work_factory() as uow:
            # 1. Retrieve and lock the invitation within
            # the specified organization.
            invitation = uow.invitations.get_by_id_for_organization_for_update(
                invitation_id=invitation_id,
                organization_id=organization_id,
            )

            if invitation is None:
                raise InvitationNotFoundError("Invitation not found.")

            # 2. Make expiration processing idempotent.
            # Repeated processing of an already expired invitation
            # does not change its original expiration timestamp.
            if invitation.status == InvitationStatus.EXPIRED:
                return invitation

            # 3. Apply the domain expiration rule.
            invitation.expire(now)

            # 4. Persist the status and timestamps.
            uow.invitations.update(invitation)
            uow.commit()

            return invitation
