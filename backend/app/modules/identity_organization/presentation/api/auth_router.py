from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.infrastructure.rate_limiting.redis_rate_limiter import (
    RedisRateLimiter,
)
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
    ForgotPasswordInput,
    LoginUserInput,
    LogoutUserInput,
    RefreshAccessTokenInput,
    RegisterUserInput,
    ResendVerificationEmailInput,
    ResetPasswordInput,
    VerifyEmailInput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidPasswordResetTokenError,
    InvalidRefreshTokenError,
)
from app.modules.identity_organization.application.use_cases.forgot_password import (
    ForgotPassword,
)
from app.modules.identity_organization.application.use_cases.login_user import (
    LoginUser,
)
from app.modules.identity_organization.application.use_cases.logout_user import (
    LogoutUser,
)
from app.modules.identity_organization.application.use_cases.refresh_access_token import (
    RefreshAccessToken,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
)
from app.modules.identity_organization.application.use_cases.reset_password import (
    ResetPassword,
)
from app.modules.identity_organization.application.use_cases.validate_password_reset_token import (
    ValidatePasswordResetToken,
)
from app.modules.identity_organization.application.use_cases.verify_email import (
    VerifyEmail,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailAlreadyRegisteredError,
    EmailNotVerifiedError,
    EmailVerificationRequiredError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidEmailAddressError,
    InvalidFullNameError,
    InvalidVerificationTokenError,
    PasswordPolicyError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_current_user,
    get_forgot_password,
    get_login_user,
    get_logout_user,
    get_refresh_access_token,
    get_register_user,
    get_resend_verification_email,
    get_reset_password,
    get_validate_password_reset_token,
    get_verify_email,
)
from app.modules.identity_organization.presentation.api.rate_limit import (
    enforce_rate_limit,
    get_rate_limiter,
    rate_limit_by_ip,
)
from app.modules.identity_organization.presentation.api.schemas.current_user_schema import (
    CurrentUserResponse,
)
from app.modules.identity_organization.presentation.api.schemas.forgot_password_schema import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
)
from app.modules.identity_organization.presentation.api.schemas.login_schema import (
    LoginUserInfo,
    LoginUserRequest,
    LoginUserResponse,
)
from app.modules.identity_organization.presentation.api.schemas.refresh_schema import (
    RefreshAccessTokenResponse,
)
from app.modules.identity_organization.presentation.api.schemas.register_schema import (
    RegisterUserRequest,
    RegisterUserResponse,
)
from app.modules.identity_organization.presentation.api.schemas.resend_verification_schema import (
    ResendVerificationRequest,
    ResendVerificationResponse,
)
from app.modules.identity_organization.presentation.api.schemas.reset_password_schema import (
    ResetPasswordRequest,
    ResetPasswordResponse,
    ValidatePasswordResetTokenRequest,
    ValidatePasswordResetTokenResponse,
)
from app.modules.identity_organization.presentation.api.schemas.verify_email_schema import (
    VerifyEmailRequest,
    VerifyEmailResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# ============================================================
# RATE LIMIT CONFIGURATIONS
# ============================================================

register_rate_limit = rate_limit_by_ip(
    scope="register",
    limit=5,
    window_seconds=900,
)

login_rate_limit = rate_limit_by_ip(
    scope="login",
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

forgot_password_rate_limit = rate_limit_by_ip(
    scope="forgot-password",
    limit=5,
    window_seconds=3600,
)

reset_password_rate_limit = rate_limit_by_ip(
    scope="reset-password",
    limit=10,
    window_seconds=3600,
)

validate_reset_token_rate_limit = rate_limit_by_ip(
    scope="validate-reset-token",
    limit=30,
    window_seconds=900,
)


# ============================================================
# REFRESH COOKIE CONFIGURATION
# ============================================================

REFRESH_TOKEN_COOKIE_NAME = "docket_refresh_token"

REFRESH_TOKEN_COOKIE_PATH = "/api/v1/auth"

REFRESH_TOKEN_COOKIE_SECURE = (
    settings.get("REFRESH_TOKEN_COOKIE_SECURE", "true").lower() == "true"
)

REFRESH_TOKEN_COOKIE_SAMESITE = settings.get(
    "REFRESH_TOKEN_COOKIE_SAMESITE",
    "lax",
).lower()


# ============================================================
# REFRESH RATE LIMIT DEPENDENCY
# ============================================================


def refresh_rate_limit(
    request: Request,
    response: Response,
    limiter: RedisRateLimiter = Depends(get_rate_limiter),
) -> None:
    """
    Apply refresh rate limiting only when a refresh cookie exists.

    Anonymous requests without a refresh cookie do not consume
    Redis rate limits.
    """

    # 1. Check whether a refresh cookie exists.
    raw_refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)

    if not raw_refresh_token:
        return

    # 2. Obtain client IP.
    client_ip = request.client.host if request.client is not None else "unknown"

    # 3. Apply a more generous refresh limit.
    enforce_rate_limit(
        limiter,
        f"refresh:ip:{client_ip}",
        limit=60,
        window_seconds=3600,
        response=response,
    )


# ============================================================
# REGISTER
# ============================================================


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

    except EmailVerificationRequiredError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "EMAIL_VERIFICATION_REQUIRED",
                    "message": (
                        "This account already exists but requires email verification."
                    ),
                }
            },
        )

    except EmailAlreadyRegisteredError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "EMAIL_ALREADY_REGISTERED",
                    "message": (
                        "An account with this email already exists. Please sign in."
                    ),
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


# ============================================================
# LOGIN
# ============================================================


@router.post(
    "/login",
    response_model=LoginUserResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(login_rate_limit)],
)
def login_user(
    request: LoginUserRequest,
    response: Response,
    use_case: LoginUser = Depends(get_login_user),
):
    # 1. Convert request schema into application DTO.
    data = LoginUserInput(
        email=request.email,
        password=request.password,
    )

    # 2. Execute Login use case.
    try:
        result = use_case.execute(data)

    except InvalidCredentialsError:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Invalid email or password.",
                }
            },
        )

    except InactiveUserError:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": {
                    "code": "INACTIVE_USER",
                    "message": ("Your account is inactive. Please contact support."),
                }
            },
        )

    except EmailNotVerifiedError:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": {
                    "code": "EMAIL_NOT_VERIFIED",
                    "message": ("Please verify your email address before signing in."),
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

    # 3. Set refresh token as HTTP-only cookie.
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=result.refresh_token,
        httponly=True,
        secure=REFRESH_TOKEN_COOKIE_SECURE,
        samesite=REFRESH_TOKEN_COOKIE_SAMESITE,
        path=REFRESH_TOKEN_COOKIE_PATH,
        max_age=int(LoginUser.REFRESH_TOKEN_EXPIRY.total_seconds()),
    )

    # 4. Return access token and user information.
    return LoginUserResponse(
        access_token=result.access_token,
        token_type="Bearer",
        expires_in=result.expires_in,
        user=LoginUserInfo(
            id=result.user_id,
            full_name=result.full_name,
            email=result.email,
        ),
    )


# ============================================================
# VERIFY EMAIL
# ============================================================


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


# ============================================================
# RESEND VERIFICATION EMAIL
# ============================================================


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
    # 1. Normalize email for consistent rate-limit keys.
    normalized_email = request.email.strip().casefold()

    # 2. Apply email-based rate limit.
    enforce_rate_limit(
        limiter,
        f"resend:email:{normalized_email}",
        limit=3,
        window_seconds=3600,
        response=response,
        header_prefix="Email-",
    )

    # 3. Convert request schema into application DTO.
    data = ResendVerificationEmailInput(
        email=request.email,
    )

    # 4. Execute resend use case.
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

    # 5. Return generic response.
    return ResendVerificationResponse(
        message=result.message,
    )


# ============================================================
# REFRESH ACCESS TOKEN
# ============================================================


@router.post(
    "/refresh",
    response_model=RefreshAccessTokenResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(refresh_rate_limit)],
)
def refresh_access_token(
    request: Request,
    response: Response,
    use_case: RefreshAccessToken = Depends(get_refresh_access_token),
):
    # 1. Read refresh token from HTTP-only cookie.
    raw_refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)

    # 2. No cookie means no authenticated session.
    # Return 401 without consuming the Redis rate limit.
    if not raw_refresh_token:
        return invalid_refresh_response()

    # 3. Convert cookie into application DTO.
    data = RefreshAccessTokenInput(
        refresh_token=raw_refresh_token,
    )

    # 4. Execute refresh use case.
    try:
        result = use_case.execute(data)

    except (
        InvalidRefreshTokenError,
        InactiveUserError,
        EmailNotVerifiedError,
    ):
        return invalid_refresh_response()

    # 5. Replace the old cookie with the new refresh token.
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=result.refresh_token,
        httponly=True,
        secure=REFRESH_TOKEN_COOKIE_SECURE,
        samesite=REFRESH_TOKEN_COOKIE_SAMESITE,
        path=REFRESH_TOKEN_COOKIE_PATH,
        max_age=result.refresh_token_expires_in,
    )

    # 6. Return the new access token.
    return RefreshAccessTokenResponse(
        access_token=result.access_token,
        token_type="Bearer",
        expires_in=result.expires_in,
    )


# ============================================================
# LOGOUT
# ============================================================


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
def logout_user(
    request: Request,
    use_case: LogoutUser = Depends(get_logout_user),
):
    # 1. Read refresh token from HTTP-only cookie.
    raw_refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)

    # 2. Revoke session if a token exists.
    if raw_refresh_token:
        data = LogoutUserInput(
            refresh_token=raw_refresh_token,
        )

        use_case.execute(data)

    # 3. Create response and clear refresh cookie.
    logout_response = Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )

    logout_response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        path=REFRESH_TOKEN_COOKIE_PATH,
        secure=REFRESH_TOKEN_COOKIE_SECURE,
        httponly=True,
        samesite=REFRESH_TOKEN_COOKIE_SAMESITE,
    )

    # 4. Return HTTP 204.
    return logout_response


# ============================================================
# CURRENT USER
# ============================================================


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    status_code=status.HTTP_200_OK,
)
def get_current_user_info(
    current_user: AuthenticateUserOutput = Depends(get_current_user),
):
    return CurrentUserResponse(
        id=current_user.user_id,
        full_name=current_user.full_name,
        email=current_user.email,
    )


# ============================================================
# HELPER: INVALID REFRESH TOKEN RESPONSE
# ============================================================


def invalid_refresh_response():
    error_response = JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": {
                "code": "INVALID_REFRESH_TOKEN",
                "message": (
                    "Refresh token is invalid or expired. Please sign in again."
                ),
            }
        },
    )

    error_response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        path=REFRESH_TOKEN_COOKIE_PATH,
        secure=REFRESH_TOKEN_COOKIE_SECURE,
        httponly=True,
        samesite=REFRESH_TOKEN_COOKIE_SAMESITE,
    )

    return error_response


# ============================================================
# FORGOT PASSWORD
# ============================================================


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(forgot_password_rate_limit)],
)
def forgot_password(
    request: ForgotPasswordRequest,
    use_case: ForgotPassword = Depends(get_forgot_password),
):
    # 1. Convert request schema into application DTO.
    data = ForgotPasswordInput(
        email=request.email,
    )

    # 2. Execute ForgotPassword use case.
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

    # 3. Return generic response.
    return ForgotPasswordResponse(
        message=result.message,
    )


# ============================================================
# VALIDATE PASSWORD RESET TOKEN
# ============================================================


@router.post(
    "/reset-password/validate",
    response_model=ValidatePasswordResetTokenResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(validate_reset_token_rate_limit)],
)
def validate_password_reset_token(
    request: ValidatePasswordResetTokenRequest,
    use_case: ValidatePasswordResetToken = Depends(get_validate_password_reset_token),
):
    try:
        use_case.execute(request.token)

    except InvalidPasswordResetTokenError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": {
                    "code": "INVALID_PASSWORD_RESET_TOKEN",
                    "message": ("Password reset token is invalid or expired."),
                }
            },
        )

    return ValidatePasswordResetTokenResponse(
        valid=True,
    )


# ============================================================
# RESET PASSWORD
# ============================================================


@router.post(
    "/reset-password",
    response_model=ResetPasswordResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(reset_password_rate_limit)],
)
def reset_password(
    request: ResetPasswordRequest,
    use_case: ResetPassword = Depends(get_reset_password),
):
    # 1. Convert request schema into application DTO.
    data = ResetPasswordInput(
        token=request.token,
        new_password=request.new_password,
    )

    # 2. Execute ResetPassword use case.
    try:
        result = use_case.execute(data)

    except InvalidPasswordResetTokenError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": {
                    "code": "INVALID_PASSWORD_RESET_TOKEN",
                    "message": ("Password reset token is invalid or expired."),
                }
            },
        )

    # 3. Return success response.
    return ResetPasswordResponse(
        message=result.message,
    )
