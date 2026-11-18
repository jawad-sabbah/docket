from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.modules.identity_organization.application.dto.auth_dto import (
    RegisterUserInput,
    VerifyEmailInput,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.application.use_cases.verify_email import (
    VerifyEmail,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidEmailAddressError,
    InvalidFullNameError,
    InvalidVerificationTokenError,
    PasswordPolicyError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_register_user,
    get_verify_email,
)
from app.modules.identity_organization.presentation.api.schemas.register_schema import (
    RegisterUserRequest,
    RegisterUserResponse,
)
from app.modules.identity_organization.presentation.api.schemas.verify_email_schema import (
    VerifyEmailRequest,
    VerifyEmailResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=RegisterUserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    request: RegisterUserRequest,
    use_case: RegisterUser = Depends(get_register_user),
):

    registration_data = RegisterUserInput(
        full_name=request.full_name,
        email=request.email,
        password=request.password,
    )

    try:
        result = use_case.execute(registration_data)

    except EmailAlreadyRegisteredError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "EMAIL_ALREADY_REGISTERED",
                    "message": "An account with this email already exists.",
                }
            },
        )

    except InvalidEmailAddressError as exc:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "INVALID_EMAIL",
                    "message": str(exc),
                }
            },
        )

    except InvalidFullNameError as exc:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "INVALID_FULL_NAME",
                    "message": str(exc),
                }
            },
        )

    except PasswordPolicyError as exc:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "INVALID_PASSWORD",
                    "message": str(exc),
                }
            },
        )

    return RegisterUserResponse(
        id=result.id,
        full_name=result.full_name,
        email=result.email,
        is_active=result.is_active,
        email_verified_at=result.email_verified_at,
        verification_email_sent=result.verification_email_sent,
    )


@router.post(
    "/email-verification/confirm",
    response_model=VerifyEmailResponse,
    status_code=status.HTTP_200_OK,
)
def verify_email(
    request: VerifyEmailRequest,
    use_case: VerifyEmail = Depends(get_verify_email),
):

    data = VerifyEmailInput(
        token=request.token,
    )

    try:
        result = use_case.execute(data)

    except InvalidVerificationTokenError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": {
                    "code": "INVALID_VERIFICATION_TOKEN",
                    "message": "Verification token is invalid or expired.",
                }
            },
        )

    return VerifyEmailResponse(
        user_id=result.user_id,
        email=result.email,
        email_verified_at=result.email_verified_at,
    )
