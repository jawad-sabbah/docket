from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.modules.identity_organization.application.exceptions import (
    ActiveOrganizationMembershipError,
    EmailDeliveryError,
    InvalidOrganizationContextError,
    InvitationEmailDeliveryError,
    InvitationPermissionDeniedError,
    PendingInvitationAlreadyExistsError,
)
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidEmailAddressError,
    InvalidInvitationRoleError,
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
    get_create_invitation,
    get_organization_context,
)
from app.modules.identity_organization.presentation.api.schemas.invitation_schema import (
    CreateInvitationRequest,
    InvitationResponse,
)

router = APIRouter(
    prefix="/organizations/invitations",
    tags=["Organization Invitations"],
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
