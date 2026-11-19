from fastapi import APIRouter, Depends, Response, status
from fastapi.responses import JSONResponse

from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RedisRateLimiter,
)
from app.modules.identity_organization.application.dto.auth_dto import (
    RegisterUserInput,
    ResendVerificationEmailInput,
    VerifyEmailInput,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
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
    get_resend_verification_email,
    get_verify_email,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    enforce_rate_limit,
    get_rate_limiter,
    rate_limit_by_ip,
)
from app.modules.identity_organization.presentation.api.schemas.register_schema import (
    RegisterUserRequest,
    RegisterUserResponse,
)
from app.modules.identity_organization.presentation.api.schemas.resend_verification_schema import (
    ResendVerificationRequest,
    ResendVerificationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.verify_email_schema import (
    VerifyEmailRequest,
    VerifyEmailResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# Rate limit configurations

register_rate_limit = rate_limit_by_ip(
    scope="register",
    limit=5,
    window_seconds=900,
)

verify_email_rate_limit = rate_limit_by_ip(
    scope="verify-email",
    limit=10,
    window_seconds=900,
)

resend_ip_rate_limit = rate_limit_by_ip(
    scope="resend-email",
    limit=10,
    window_seconds=3600,
)


# REGISTER USER


@router.post(
    "/register",
    response_model=RegisterUserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(register_rate_limit)],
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


# VERIFY EMAIL


@router.post(
    "/email-verification/confirm",
    response_model=VerifyEmailResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(verify_email_rate_limit)],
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


# RESEND VERIFICATION EMAIL


@router.post(
    "/email-verification/resend",
    response_model=ResendVerificationResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(resend_ip_rate_limit)],
)
def resend_verification_email(
    request: ResendVerificationRequest,
    response: Response,
    use_case: ResendVerificationEmail = Depends(get_resend_verification_email),
    limiter: RedisRateLimiter = Depends(get_rate_limiter),
):

    # 1. Normalize email for consistent rate-limit keys
    normalized_email = request.email.strip().casefold()

    # 2. Apply email-based rate limit
    enforce_rate_limit(
        limiter,
        f"resend:email:{normalized_email}",
        limit=3,
        window_seconds=3600,
        response=response,
        header_prefix="Email-",
    )

    # 3. Convert request schema into application DTO
    data = ResendVerificationEmailInput(
        email=request.email,
    )

    # 4. Execute resend use case
    try:
        result = use_case.execute(data)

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

    # 5. Return generic response
    return ResendVerificationResponse(
        message=result.message,
    )
