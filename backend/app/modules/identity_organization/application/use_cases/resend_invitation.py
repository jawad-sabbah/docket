from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import UUID

from app.modules.identity_organization.application.dto.invitation_dto import (
    ResendInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
    InvalidOrganizationContextError,
    InvitationEmailDeliveryError,
    InvitationPermissionDeniedError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.send_invitation_email import (
    SendInvitationEmail,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationNotPendingError,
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


class ResendInvitation:
    """
    Resends an existing organization invitation.

    Responsibilities:
        - Validate invitation-management permission.
        - Retrieve the invitation within the current organization.
        - Lock the invitation before modifying it.
        - Generate and rotate the invitation token.
        - Extend invitation expiration.
        - Persist changes before email delivery.
        - Return safe invitation metadata.

    Does not create a new invitation record.
    """

    def __init__(
        self,
        *,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_manager: InvitationTokenManager,
        send_invitation_email: SendInvitationEmail,
        permission_checker: CheckPermission,
        invitation_lifetime: timedelta,
    ):

        if invitation_lifetime <= timedelta(0):
            raise ValueError("Invitation lifetime must be positive.")

        self._unit_of_work_factory = unit_of_work_factory
        self._token_manager = token_manager
        self._send_invitation_email = send_invitation_email
        self._permission_checker = permission_checker
        self._invitation_lifetime = invitation_lifetime

    def execute(
        self,
        *,
        invitation_id: UUID,
        context: OrganizationContext,
        now: datetime,
    ) -> ResendInvitationOutput:

        # 1. Validate organization context.
        if not isinstance(context, OrganizationContext):
            raise InvalidOrganizationContextError(
                "A valid organization context is required."
            )

        # 2. Validate timestamp.
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Invitation resend timestamp must be timezone-aware.")

        # 3. Validate invitation-management permission.
        can_invite = self._permission_checker.execute(
            context=context,
            permission=Permission.INVITE_MEMBERS,
        )

        if not can_invite:
            raise InvitationPermissionDeniedError(
                "Insufficient permissions to resend invitations."
            )

        # 4. Retrieve and update invitation transactionally.
        with self._unit_of_work_factory() as uow:
            # Verify organization is available.
            organization = uow.organizations.get_by_id(context.organization_id)

            if organization is None or organization.status != "active":
                raise InvalidOrganizationContextError("Organization is unavailable.")

            # Retrieve invitation using organization-scoped locking.
            invitation = uow.invitations.get_by_id_for_organization_for_update(
                invitation_id=invitation_id,
                organization_id=context.organization_id,
            )

            if invitation is None:
                raise InvitationNotFoundError("Invitation not found.")

            # Reject previously expired invitations.
            if invitation.status == InvitationStatus.EXPIRED:
                raise InvitationExpiredError("Expired invitations cannot be resent.")

            # Reject accepted or revoked invitations.
            if invitation.status != InvitationStatus.PENDING:
                raise InvitationNotPendingError(
                    "Only pending invitations can be resent."
                )

            # Persist expiration if the pending invitation
            # has reached its expiration timestamp.
            if now >= invitation.expires_at:
                invitation.expire(now)

                uow.invitations.update(invitation)

                uow.commit()

                raise InvitationExpiredError("Invitation has expired.")

            # 5. Generate a new secure token.
            generated_token = self._token_manager.generate()

            # 6. Calculate the new expiration.
            new_expires_at = now + self._invitation_lifetime

            # 7. Rotate token and update invitation lifecycle.
            invitation.resend(
                new_token_hash=generated_token.token_hash,
                new_expires_at=new_expires_at,
                now=now,
            )

            # 8. Persist updated invitation.
            uow.invitations.update(invitation)

            uow.commit()

        # 9. Send the new invitation email after commit.
        try:
            self._send_invitation_email.execute(
                invitation=invitation,
                raw_token=generated_token.raw_token,
                organization_name=organization.name,
                now=now,
            )

        except EmailDeliveryError as exc:
            raise InvitationEmailDeliveryError(
                invitation_id=invitation.id,
            ) from exc

        # 10. Return safe invitation metadata.
        return ResendInvitationOutput(
            id=invitation.id,
            invited_email=invitation.invited_email.value,
            organization_id=invitation.organization_id,
            assigned_role=invitation.assigned_role,
            status=invitation.status,
            expires_at=invitation.expires_at,
        )
