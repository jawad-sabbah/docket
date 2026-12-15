from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    EmailDeliveryError,
    InvalidAccessTokenError,
    InvalidOrganizationContextError,
    InvitationEmailDeliveryError,
    InvitationEmailMismatchError,
    InvitationOrganizationUnavailableError,
    InvitationPermissionDeniedError,
    PendingInvitationAlreadyExistsError,
)
from app.modules.identity_organization.application.use_cases.accept_invitation import (
    AcceptInvitation,
)
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.application.use_cases.list_pending_invitations import (
    ListPendingInvitations,
)
from app.modules.identity_organization.application.use_cases.resend_invitation import (
    ResendInvitation,
)
from app.modules.identity_organization.application.use_cases.revoke_invitation import (
    RevokeInvitation,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidEmailAddressError,
    InvalidInvitationRoleError,
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationNotPendingError,
    MembershipNotInactiveError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
)
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    require_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_accept_invitation,
    get_create_invitation,
    get_current_user,
    get_list_pending_invitations,
    get_organization_context,
    get_resend_invitation,
    get_revoke_invitation,
)
from app.modules.identity_organization.presentation.api.schemas.accept_invitation_schema import (
    AcceptInvitationRequest,
    AcceptInvitationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.invitation_schema import (
    CreateInvitationRequest,
    InvitationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.pending_invitation_schema import (
    InvitationInviterResponse,
    PendingInvitationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.shared.pagination_schema import (
    PaginatedResponse,
    PaginationMetadata,
)

router = APIRouter(
    prefix="/organizations/invitations",
    tags=["Organization Invitations"],
)

acceptance_router = APIRouter(
    prefix="/invitations",
    tags=["Invitations"],
)


def error_response(
    status_code: int,
    code: str,
    message: str,
    **details,
):
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                **details,
            }
        },
    )


@router.post(
    "",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_permission(Permission.INVITE_MEMBERS)),
        Depends(require_permission(Permission.ASSIGN_ROLES)),
    ],
)
def create_invitation(
    request: CreateInvitationRequest,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: CreateInvitation = Depends(get_create_invitation),
):
    """
    Create and email an invitation to join the current organization.

    Authentication and organization context are provided by DOC-22.
    Invitation and role-assignment permissions are provided by DOC-23.
    """

    try:
        result = use_case.execute(
            invited_email=EmailAddress(request.invited_email),
            assigned_role=request.assigned_role,
            context=context,
            now=datetime.now(timezone.utc),
        )

    except ActiveOrganizationMembershipError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS",
            "This user is already an active member of the organization.",
        )

    except PendingInvitationAlreadyExistsError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "PENDING_INVITATION_ALREADY_EXISTS",
            "A pending invitation already exists for this email.",
        )

    except InvitationEmailDeliveryError as exc:
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "INVITATION_EMAIL_DELIVERY_FAILED",
            (
                "The invitation was created, but its email could not "
                "be delivered. Use the invitation ID to retry delivery "
                "instead of creating another invitation."
            ),
            invitation_id=str(exc.invitation_id),
        )

    except EmailDeliveryError:
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "EMAIL_DELIVERY_FAILED",
            "The invitation email could not be delivered.",
        )

    except InvitationPermissionDeniedError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "INVITATION_PERMISSION_DENIED",
            "You do not have permission to create invitations.",
        )

    except InvalidOrganizationContextError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_ACCESS_DENIED",
            "Organization access denied.",
        )

    except InvalidInvitationRoleError:
        return error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "INVALID_INVITATION_ROLE",
            "The requested invitation role is invalid.",
        )

    except InvalidEmailAddressError:
        return error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "INVALID_EMAIL_ADDRESS",
            "The invited email address is invalid.",
        )

    return InvitationResponse(
        id=result.id,
        invited_email=result.invited_email,
        organization_id=result.organization_id,
        assigned_role=result.assigned_role,
        status=result.status,
        expires_at=result.expires_at,
    )


@router.post(
    "/{invitation_id}/resend",
    response_model=InvitationResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.INVITE_MEMBERS)),
    ],
)
def resend_invitation(
    invitation_id: UUID,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: ResendInvitation = Depends(get_resend_invitation),
):
    """
    Resend an existing organization invitation.

    Requires:
        - Authentication.
        - Validated organization context.
        - Invitation-management permission.

    The endpoint does not create another invitation record.
    """

    try:
        result = use_case.execute(
            invitation_id=invitation_id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    except InvitationNotFoundError:
        return error_response(
            status.HTTP_404_NOT_FOUND,
            "INVITATION_NOT_FOUND",
            "Invitation not found.",
        )

    except InvitationExpiredError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_EXPIRED",
            "Expired invitations cannot be resent.",
        )

    except InvitationNotPendingError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_NOT_PENDING",
            "Only pending invitations can be resent.",
        )

    except InvitationEmailDeliveryError as exc:
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "INVITATION_EMAIL_DELIVERY_FAILED",
            "Invitation was updated, but email delivery failed.",
            invitation_id=str(exc.invitation_id),
        )

    except InvitationPermissionDeniedError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "INVITATION_PERMISSION_DENIED",
            "You do not have permission to resend invitations.",
        )

    except InvalidOrganizationContextError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_ACCESS_DENIED",
            "Organization access denied.",
        )

    return InvitationResponse(
        id=result.id,
        invited_email=result.invited_email,
        organization_id=result.organization_id,
        assigned_role=result.assigned_role,
        status=result.status,
        expires_at=result.expires_at,
    )


@router.delete(
    "/{invitation_id}",
    response_model=InvitationResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.INVITE_MEMBERS)),
    ],
)
def revoke_invitation(
    invitation_id: UUID,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: RevokeInvitation = Depends(get_revoke_invitation),
):
    """
    Revoke a pending invitation belonging to the current organization.

    Requires authentication, validated organization context,
    and invitation-management permission.
    """

    try:
        result = use_case.execute(
            invitation_id=invitation_id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    except InvitationNotFoundError:
        return error_response(
            status.HTTP_404_NOT_FOUND,
            "INVITATION_NOT_FOUND",
            "Invitation not found.",
        )

    except InvitationExpiredError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_EXPIRED",
            "The invitation has expired and cannot be revoked.",
        )

    except InvitationNotPendingError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_NOT_PENDING",
            "Only pending invitations can be revoked.",
        )

    except InvitationPermissionDeniedError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "INVITATION_PERMISSION_DENIED",
            "You do not have permission to revoke invitations.",
        )

    except InvalidOrganizationContextError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_ACCESS_DENIED",
            "Organization access denied.",
        )

    return InvitationResponse(
        id=result.id,
        invited_email=result.invited_email.value,
        organization_id=result.organization_id,
        assigned_role=result.assigned_role,
        status=result.status,
        expires_at=result.expires_at,
    )


# ============================================================
# ACCEPT INVITATION (DOC-27)
# ============================================================


@acceptance_router.post(
    "/accept",
    response_model=AcceptInvitationResponse,
    status_code=status.HTTP_200_OK,
)
def accept_invitation(
    request: AcceptInvitationRequest,
    current_user: AuthenticateUserOutput = Depends(get_current_user),
    use_case: AcceptInvitation = Depends(get_accept_invitation),
):
    """
    Accept an organization invitation.

    Requires:
        - Authentication.
        - Active user account.
        - Verified email address.
        - Valid pending invitation token.
        - Matching authenticated and invited email addresses.

    Organization and assigned role are retrieved
    exclusively from the invitation record.

    Organization context is not required.
    """

    try:
        result = use_case.execute(
            raw_token=request.token,
            authenticated_user_id=current_user.user_id,
            now=datetime.now(timezone.utc),
        )

    except InvalidInvitationTokenError:
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_INVITATION_TOKEN",
            "Invitation token is invalid.",
        )

    except InvitationExpiredError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_EXPIRED",
            "This invitation has expired.",
        )

    except InvitationNotPendingError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_NOT_PENDING",
            "This invitation is no longer pending.",
        )

    except InvitationEmailMismatchError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "INVITATION_EMAIL_MISMATCH",
            "Your authenticated email does not match the invited email address.",
        )

    except EmailNotVerifiedError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "EMAIL_NOT_VERIFIED",
            "Verify your email address before accepting this invitation.",
        )

    except InactiveUserError:
        return error_response(
            status.HTTP_403_FORBIDDEN,
            "INACTIVE_USER",
            "Your account is inactive.",
        )

    except ActiveOrganizationMembershipError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS",
            "You are already an active member of this organization.",
        )

    except InvitationOrganizationUnavailableError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVITATION_ORGANIZATION_UNAVAILABLE",
            "The organization associated with this invitation is unavailable.",
        )

    except InvalidAccessTokenError:
        return error_response(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_ACCESS_TOKEN",
            "Authentication is invalid.",
        )

    except MembershipNotInactiveError:
        return error_response(
            status.HTTP_409_CONFLICT,
            "INVALID_MEMBERSHIP_STATE",
            "The existing membership cannot be reactivated.",
        )

    return AcceptInvitationResponse(
        membership_id=result.membership_id,
        organization_id=result.organization_id,
        role=result.role,
        status=result.status,
        accepted_at=result.accepted_at,
    )


# ============================================================
# LIST PENDING ORGANIZATION INVITATIONS
# ============================================================


@router.get(
    "",
    response_model=PaginatedResponse[PendingInvitationResponse],
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.MANAGE_WORKSPACE)),
    ],
)
def list_pending_invitations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    context: OrganizationContext = Depends(get_organization_context),
    use_case: ListPendingInvitations = Depends(get_list_pending_invitations),
):
    """
    Retrieve paginated pending invitations belonging
    to the current organization.

    Requires:
        - Authentication.
        - Validated organization context.
        - MANAGE_WORKSPACE permission.

    Only non-expired pending invitations are returned.

    Raw invitation tokens and token hashes are never exposed.
    """

    result = use_case.execute(
        context=context,
        page=page,
        page_size=page_size,
        now=datetime.now(timezone.utc),
    )

    return PaginatedResponse[PendingInvitationResponse](
        items=[
            PendingInvitationResponse(
                invitation_id=item.invitation_id,
                invited_email=item.invited_email,
                assigned_role=item.assigned_role,
                status=item.status,
                invited_by=(
                    InvitationInviterResponse(
                        user_id=item.invited_by.user_id,
                        full_name=item.invited_by.full_name,
                        email=item.invited_by.email,
                    )
                    if item.invited_by is not None
                    else None
                ),
                created_at=item.created_at,
                expires_at=item.expires_at,
            )
            for item in result.items
        ],
        pagination=PaginationMetadata(
            page=result.page,
            page_size=result.page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
            has_next=result.has_next,
            has_previous=result.has_previous,
        ),
    )
