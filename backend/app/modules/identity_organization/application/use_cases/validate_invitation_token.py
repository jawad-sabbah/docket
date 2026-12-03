from collections.abc import Callable
from datetime import datetime

from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)


class ValidateInvitationToken:
    """
    Application use case responsible for validating an invitation token.

    It hashes the submitted token, retrieves the corresponding invitation,
    and validates its lifecycle state and expiration.

    Expired pending invitations are updated to EXPIRED.

    This use case does not accept invitations or create memberships.
    """

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_manager: InvitationTokenManager,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_manager = token_manager

    def execute(
        self,
        *,
        raw_token: str,
        now: datetime,
    ) -> Invitation:

        # 1. Hash the submitted raw token.
        token_hash = self._token_manager.hash_token(raw_token)

        with self._unit_of_work_factory() as uow:
            # 2. Retrieve invitation using its token hash.
            invitation = uow.invitations.get_by_token_hash(token_hash)

            # 3. Reject unknown tokens.
            if invitation is None:
                raise InvalidInvitationTokenError("Invalid invitation token.")

            # 4. Only pending invitations can be validated.
            if invitation.status != InvitationStatus.PENDING:
                raise InvitationNotPendingError("Invitation is no longer pending.")

            # 5. Mark expired invitations and persist the change.
            if now >= invitation.expires_at:
                invitation.expire(now)

                uow.invitations.update(invitation)

                uow.commit()

                raise InvitationExpiredError("Invitation has expired.")

            # 6. Return the valid invitation.
            return invitation
