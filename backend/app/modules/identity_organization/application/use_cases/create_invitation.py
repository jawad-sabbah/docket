from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import uuid4

from app.modules.identity_organization.application.dto.invitation_dto import (
    CreateInvitationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    EmailDeliveryError,
    InvalidOrganizationContextError,
    InvitationEmailDeliveryError,
    InvitationPermissionDeniedError,
    PendingInvitationAlreadyExistsError,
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
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationRoleError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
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


class CreateInvitation:
    """
    Creates an employee invitation within an organization.

    Validates authorization, organization availability,
    existing memberships, and duplicate pending invitations.

    The organization row is locked during validation and
    invitation persistence to prevent concurrent duplicates.

    The invitation is committed before email delivery.
    Raw invitation tokens are never persisted or returned.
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
        invited_email: EmailAddress,
        assigned_role: MembershipRole,
        context: OrganizationContext,
        now: datetime,
    ) -> CreateInvitationOutput:

        # 1. Validate organization context.
        if not isinstance(context, OrganizationContext):
            raise InvalidOrganizationContextError(
                "A valid organization context is required."
            )

        # 2. Validate timestamp.
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Invitation creation timestamp must be timezone-aware.")

        # 3. Validate email value object.
        if not isinstance(invited_email, EmailAddress):
            raise TypeError("Invited email must be an EmailAddress object.")

        # 4. Validate requested role.
        if not isinstance(assigned_role, MembershipRole):
            try:
                assigned_role = MembershipRole(assigned_role)
            except (ValueError, TypeError) as exc:
                raise InvalidInvitationRoleError("Invalid invitation role.") from exc

        # 5. Validate invitation-management permission.
        can_invite = self._permission_checker.execute(
            context=context,
            permission=Permission.INVITE_MEMBERS,
        )

        # 6. Validate role-assignment permission.
        can_assign_roles = self._permission_checker.execute(
            context=context,
            permission=Permission.ASSIGN_ROLES,
        )

        if not can_invite or not can_assign_roles:
            raise InvitationPermissionDeniedError(
                "Insufficient permissions to invite employees or assign roles."
            )

        # 7. Validate organization and duplicate conditions
        # within a single transaction.
        with self._unit_of_work_factory() as uow:
            # Lock organization row to serialize invitation
            # creation requests within this organization.
            organization = uow.organizations.get_by_id_for_update(
                context.organization_id
            )

            if organization is None or organization.status != "active":
                raise InvalidOrganizationContextError("Organization is unavailable.")

            # 8. Find an existing Docket user by normalized email.
            existing_user = uow.users.get_by_email(invited_email)

            # 9. Check whether this user already belongs
            # to the current organization.
            if existing_user is not None:
                membership = uow.memberships.get_by_user_and_organization(
                    existing_user.id,
                    context.organization_id,
                )

                if membership is not None and membership.status == "active":
                    raise ActiveOrganizationMembershipError(
                        "This user is already an active member of the organization."
                    )

            # 10. Check for an existing unexpired pending invitation.
            pending_invitations = uow.invitations.get_pending_by_email_and_organization(
                invited_email=invited_email,
                organization_id=context.organization_id,
                now=now,
            )

            if pending_invitations:
                raise PendingInvitationAlreadyExistsError(
                    "A pending invitation already exists for this email."
                )

            # 11. Generate token only after all validations pass.
            generated_token = self._token_manager.generate()

            expires_at = now + self._invitation_lifetime

            # 12. Create the domain invitation.
            invitation = Invitation(
                id=uuid4(),
                organization_id=context.organization_id,
                invited_email=invited_email,
                invited_by_membership_id=context.membership_id,
                assigned_role=assigned_role,
                token_hash=generated_token.token_hash,
                status=InvitationStatus.PENDING,
                expires_at=expires_at,
                created_at=now,
                updated_at=now,
            )

            # 13. Persist and commit.
            uow.invitations.add(invitation)

            uow.commit()

        # 14. Send email after successful database commit.
        # Delivery failures are propagated without rolling
        # back the persisted invitation.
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

        # 15. Return safe invitation metadata.
        return CreateInvitationOutput(
            id=invitation.id,
            invited_email=invitation.invited_email.value,
            organization_id=invitation.organization_id,
            assigned_role=invitation.assigned_role,
            status=invitation.status,
            expires_at=invitation.expires_at,
        )
