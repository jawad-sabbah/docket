from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

from app.modules.identity_organization.application.dto.invitation_dto import (
    AcceptInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    InvalidAccessTokenError,
    InvitationEmailMismatchError,
    InvitationOrganizationUnavailableError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
    MembershipNotInactiveError,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)


class AcceptInvitation:
    """
    Accepts an organization invitation for an authenticated user.

    Responsibilities:
        - Validate and hash the submitted invitation token.
        - Retrieve and lock the invitation.
        - Validate invitation lifecycle and expiration.
        - Retrieve and verify the authenticated user.
        - Verify that the user's email matches the invited email.
        - Verify that the organization is available.
        - Create or reactivate the organization membership.
        - Mark the invitation as accepted.
        - Persist all changes within one transaction.

    Organization ID and assigned role are always retrieved
    from the original invitation record.

    Membership creation and invitation acceptance are committed
    together using the Unit of Work.
    """

    def __init__(
        self,
        *,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_manager: InvitationTokenManager,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_manager = token_manager

    def execute(
        self,
        *,
        raw_token: str,
        authenticated_user_id: UUID,
        now: datetime,
    ) -> AcceptInvitationOutput:

        # 1. Validate acceptance timestamp.
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Invitation acceptance timestamp must be timezone-aware.")

        # 2. Validate authenticated user ID.
        if not isinstance(authenticated_user_id, UUID):
            raise InvalidAccessTokenError("Authenticated user could not be identified.")

        # 3. Hash the submitted invitation token.
        token_hash = self._token_manager.hash_token(raw_token)

        # 4. Start one transaction for the complete acceptance workflow.
        with self._unit_of_work_factory() as uow:
            # 5. Retrieve and lock the invitation using its token hash.
            invitation = uow.invitations.get_by_token_hash_for_update(token_hash)

            if invitation is None:
                raise InvalidInvitationTokenError("Invalid invitation token.")

            # 6. Verify invitation lifecycle.
            if invitation.status != InvitationStatus.PENDING:
                raise InvitationNotPendingError("Invitation is no longer pending.")

            # 7. Detect expiration.
            if now >= invitation.expires_at:
                invitation.expire(now)

                uow.invitations.update(invitation)

                # Persist the expired state.
                uow.commit()

                raise InvitationExpiredError("Invitation has expired.")

            # 8. Retrieve the authenticated user.
            user = uow.users.get_by_id(authenticated_user_id)

            if user is None:
                raise InvalidAccessTokenError("Authenticated user could not be found.")

            # 9. Verify account activation.
            if not user.is_active:
                raise InactiveUserError("Your account is inactive.")

            # 10. Verify email verification.
            if user.email_verified_at is None:
                raise EmailNotVerifiedError(
                    "Your email address must be verified before accepting an invitation."
                )

            # 11. Verify authenticated email against invited email.
            #
            # EmailAddress normalizes addresses using lowercase
            # and whitespace trimming, so comparison is consistent.
            if user.email != invitation.invited_email:
                raise InvitationEmailMismatchError(
                    "Your authenticated email does not match the invited email address."
                )

            # 12. Retrieve the organization from the invitation.
            organization = uow.organizations.get_by_id(invitation.organization_id)

            if organization is None or organization.status != "active":
                raise InvitationOrganizationUnavailableError(
                    "The organization is unavailable."
                )

            # 13. Check for an existing membership.
            membership = uow.memberships.get_by_user_and_organization(
                user.id,
                invitation.organization_id,
            )

            if membership is None:
                # 14A. Create a new membership.
                membership = Membership(
                    id=uuid4(),
                    user_id=user.id,
                    organization_id=invitation.organization_id,
                    role=invitation.assigned_role,
                    status="active",
                    created_at=now,
                    updated_at=now,
                )

                uow.memberships.save(membership)

            elif membership.status == "active":
                # 14B. Prevent duplicate active memberships.
                raise ActiveOrganizationMembershipError(
                    "You are already an active member of this organization."
                )

            elif membership.status == "inactive":
                # 14C. Reactivate an existing inactive membership.
                #
                # Preserve its ID, user ID, organization ID,
                # and original creation timestamp.
                #
                # The assigned role comes from the invitation.
                membership.reactivate(
                    role=invitation.assigned_role,
                    now=now,
                )

                uow.memberships.update(membership)

            else:
                raise MembershipNotInactiveError(
                    "The existing membership cannot be reactivated."
                )

            # 15. Accept the invitation.
            #
            # This changes its status to ACCEPTED and records
            # accepted_at and updated_at.
            invitation.accept(now)

            uow.invitations.update(invitation)

            # 16. Commit membership and invitation together.
            uow.commit()

            # 17. Build safe acceptance output.
            result = AcceptInvitationOutput(
                membership_id=membership.id,
                organization_id=membership.organization_id,
                role=membership.role,
                status=membership.status,
                accepted_at=invitation.accepted_at,
            )

        # 18. Return the result after successful transaction.
        return result
