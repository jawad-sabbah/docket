from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.dto.organization_dto import (
    CreateOrganizationInput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
    MembershipPermissionDeniedError,
    OrganizationSlugUnavailableError,
)
from app.modules.identity_organization.application.use_cases.create_organization import (
    CreateOrganization,
)
from app.modules.identity_organization.application.use_cases.get_organization_member import (
    GetOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.list_organization_members import (
    ListOrganizationMembers,
)
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.update_member_role import (
    UpdateMemberRole,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidMembershipRoleError,
    LastActiveOrganizationOwnerError,
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotFoundError,
    OrganizationOwnerModificationNotAllowedError,
    OwnerRoleAssignmentNotAllowedError,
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
    get_create_organization,
    get_current_user,
    get_list_organization_members,
    get_organization_context,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_organization_member as get_organization_member_use_case,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_remove_organization_member as get_remove_organization_member_use_case,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_update_member_role as get_update_member_role_use_case,
)
from app.modules.identity_organization.presentation.api.schemas.create_organization_schema import (
    CreateOrganizationRequest,
    CreateOrganizationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.membership_management_schema import (
    RemoveOrganizationMemberResponse,
    UpdateMemberRoleRequest,
    UpdateMemberRoleResponse,
)
from app.modules.identity_organization.presentation.api.schemas.organization_member_schema import (
    OrganizationMemberResponse,
)
from app.modules.identity_organization.presentation.api.schemas.shared.pagination_schema import (
    PaginatedResponse,
    PaginationMetadata,
)

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
)


def membership_error_response(
    status_code: int,
    code: str,
    message: str,
):
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
            }
        },
    )


@router.post(
    "",
    response_model=CreateOrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_organization(
    request: CreateOrganizationRequest,
    current_user: AuthenticateUserOutput = Depends(get_current_user),
    use_case: CreateOrganization = Depends(get_create_organization),
):
    data = CreateOrganizationInput(
        name=request.name,
    )

    try:
        result = use_case.execute(
            data,
            owner_user_id=current_user.user_id,
        )

    except OrganizationSlugUnavailableError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "ORGANIZATION_SLUG_UNAVAILABLE",
                    "message": "Unable to generate a unique organization slug.",
                }
            },
        )

    return CreateOrganizationResponse(
        id=result.id,
        name=result.name,
        slug=result.slug,
        status=result.status,
        role=result.role,
    )


# ============================================================
# LIST ORGANIZATION MEMBERS
# ============================================================


@router.get(
    "/members",
    response_model=PaginatedResponse[OrganizationMemberResponse],
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.MANAGE_WORKSPACE)),
    ],
)
def list_organization_members(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    context: OrganizationContext = Depends(get_organization_context),
    use_case: ListOrganizationMembers = Depends(get_list_organization_members),
):
    """
    Retrieve paginated members of the current organization.

    Requires:
        - Authentication.
        - Validated organization context.
        - MANAGE_WORKSPACE permission.

    Organization ID is obtained exclusively from
    the validated organization context.
    """

    result = use_case.execute(
        context=context,
        page=page,
        page_size=page_size,
    )

    return PaginatedResponse[OrganizationMemberResponse](
        items=[
            OrganizationMemberResponse(
                membership_id=item.membership_id,
                user_id=item.user_id,
                full_name=item.full_name,
                email=item.email,
                role=item.role,
                status=item.status,
                joined_at=item.joined_at,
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


# ============================================================
# GET ORGANIZATION MEMBER DETAILS
# ============================================================


@router.get(
    "/members/{membership_id}",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.MANAGE_WORKSPACE)),
    ],
)
def get_organization_member(
    membership_id: UUID,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: GetOrganizationMember = Depends(get_organization_member_use_case),
):
    """
    Retrieve an individual member belonging to the current organization.

    Requires:
        - Authentication.
        - Validated organization context.
        - MANAGE_WORKSPACE permission.

    Membership lookup is scoped to the current organization.
    """

    result = use_case.execute(
        context=context,
        membership_id=membership_id,
    )

    if result is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": {
                    "code": "ORGANIZATION_MEMBER_NOT_FOUND",
                    "message": "Organization member not found.",
                }
            },
        )

    return OrganizationMemberResponse(
        membership_id=result.membership_id,
        user_id=result.user_id,
        full_name=result.full_name,
        email=result.email,
        role=result.role,
        status=result.status,
        joined_at=result.joined_at,
    )


# ============================================================
# UPDATE ORGANIZATION MEMBER ROLE (DOC-29)
# ============================================================


@router.patch(
    "/members/{membership_id}/role",
    response_model=UpdateMemberRoleResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.ASSIGN_ROLES)),
    ],
)
def update_organization_member_role(
    membership_id: UUID,
    request: UpdateMemberRoleRequest,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: UpdateMemberRole = Depends(get_update_member_role_use_case),
):
    """
    Update the role assigned to an organization member.
    """

    try:
        result = use_case.execute(
            membership_id=membership_id,
            new_role=request.new_role,
            context=context,
            now=datetime.now(timezone.utc),
        )

    except MembershipNotFoundError:
        return membership_error_response(
            status.HTTP_404_NOT_FOUND,
            "ORGANIZATION_MEMBER_NOT_FOUND",
            "Organization member not found.",
        )

    except MembershipPermissionDeniedError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "MEMBERSHIP_PERMISSION_DENIED",
            "You do not have permission to modify member roles.",
        )

    except OrganizationOwnerModificationNotAllowedError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED",
            "You cannot modify this organization Owner.",
        )

    except LastActiveOrganizationOwnerError:
        return membership_error_response(
            status.HTTP_409_CONFLICT,
            "LAST_ACTIVE_ORGANIZATION_OWNER",
            "The last active organization Owner cannot be demoted.",
        )

    except MembershipNotActiveError:
        return membership_error_response(
            status.HTTP_409_CONFLICT,
            "MEMBERSHIP_NOT_ACTIVE",
            "Only active memberships can have their roles changed.",
        )

    except OwnerRoleAssignmentNotAllowedError:
        return membership_error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "OWNER_ROLE_ASSIGNMENT_NOT_ALLOWED",
            "The OWNER role cannot be assigned through this endpoint.",
        )

    except InvalidMembershipRoleError:
        return membership_error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "INVALID_MEMBERSHIP_ROLE",
            "The requested membership role is invalid.",
        )

    except InvalidOrganizationContextError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_ACCESS_DENIED",
            "Organization access denied.",
        )

    return UpdateMemberRoleResponse(
        acting_user_id=result.acting_user_id,
        organization_id=result.organization_id,
        membership_id=result.membership_id,
        previous_role=result.previous_role,
        new_role=result.new_role,
        modified_at=result.modified_at,
    )


# ============================================================
# REMOVE ORGANIZATION MEMBER (DOC-29)
# ============================================================


@router.delete(
    "/members/{membership_id}",
    response_model=RemoveOrganizationMemberResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_permission(Permission.MANAGE_WORKSPACE)),
    ],
)
def remove_organization_member(
    membership_id: UUID,
    context: OrganizationContext = Depends(get_organization_context),
    use_case: RemoveOrganizationMember = Depends(
        get_remove_organization_member_use_case
    ),
):
    """
    Remove an employee from the current organization.

    The membership is deactivated, not deleted.
    The global user account remains intact.
    """

    try:
        result = use_case.execute(
            membership_id=membership_id,
            context=context,
            now=datetime.now(timezone.utc),
        )

    except MembershipNotFoundError:
        return membership_error_response(
            status.HTTP_404_NOT_FOUND,
            "ORGANIZATION_MEMBER_NOT_FOUND",
            "Organization member not found.",
        )

    except MembershipPermissionDeniedError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "MEMBERSHIP_PERMISSION_DENIED",
            "You do not have permission to remove organization members.",
        )

    except OrganizationOwnerModificationNotAllowedError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED",
            "You cannot remove this organization Owner.",
        )

    except LastActiveOrganizationOwnerError:
        return membership_error_response(
            status.HTTP_409_CONFLICT,
            "LAST_ACTIVE_ORGANIZATION_OWNER",
            "The last active organization Owner cannot be removed.",
        )

    except MembershipAlreadyInactiveError:
        return membership_error_response(
            status.HTTP_409_CONFLICT,
            "MEMBERSHIP_ALREADY_INACTIVE",
            "This organization membership is already inactive.",
        )

    except MembershipNotActiveError:
        return membership_error_response(
            status.HTTP_409_CONFLICT,
            "MEMBERSHIP_NOT_ACTIVE",
            "Only active memberships can be removed.",
        )

    except InvalidOrganizationContextError:
        return membership_error_response(
            status.HTTP_403_FORBIDDEN,
            "ORGANIZATION_ACCESS_DENIED",
            "Organization access denied.",
        )

    return RemoveOrganizationMemberResponse(
        acting_user_id=result.acting_user_id,
        organization_id=result.organization_id,
        membership_id=result.membership_id,
        previous_role=result.previous_role,
        previous_status=result.previous_status,
        new_status=result.new_status,
        removed_at=result.removed_at,
    )
