from datetime import timedelta
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserInput,
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
    InvalidOrganizationContextError,
)
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.application.interfaces.password_hasher import (
    PasswordHasher,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.accept_invitation import (
    AcceptInvitation,
)
from app.modules.identity_organization.application.use_cases.authenticate_user import (
    AuthenticateUser,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.application.use_cases.create_organization import (
    CreateOrganization,
)
from app.modules.identity_organization.application.use_cases.forgot_password import (
    ForgotPassword,
)
from app.modules.identity_organization.application.use_cases.get_organization_member import (
    GetOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.list_organization_members import (
    ListOrganizationMembers,
)
from app.modules.identity_organization.application.use_cases.list_pending_invitations import (
    ListPendingInvitations,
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
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.resend_invitation import (
    ResendInvitation,
)
from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
)
from app.modules.identity_organization.application.use_cases.reset_password import (
    ResetPassword,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.application.use_cases.revoke_invitation import (
    RevokeInvitation,
)
from app.modules.identity_organization.application.use_cases.send_invitation_email import (
    SendInvitationEmail,
)
from app.modules.identity_organization.application.use_cases.update_member_role import (
    UpdateMemberRole,
)
from app.modules.identity_organization.application.use_cases.validate_password_reset_token import (
    ValidatePasswordResetToken,
)
from app.modules.identity_organization.application.use_cases.verify_email import (
    VerifyEmail,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.infrastructure.email.resend_email_sender import (
    ResendEmailSender,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.argon2_hasher import (
    Argon2PasswordHasher,
)
from app.modules.identity_organization.infrastructure.security.jwt_access_token_service import (
    JWTAccessTokenService,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)

# Configure HTTP Bearer authentication
bearer_scheme = HTTPBearer(
    auto_error=False,
)


def get_email_sender() -> EmailSender:

    api_key = settings.get("RESEND_API_KEY")
    from_email = settings.get("EMAIL_FROM")

    if not api_key or not from_email:
        raise RuntimeError("Resend configuration is missing.")

    return ResendEmailSender(
        api_key=api_key,
        from_email=from_email,
    )


def get_register_user() -> RegisterUser:

    email_verification_url = settings.get("EMAIL_VERIFICATION_URL")

    if not email_verification_url:
        raise RuntimeError("Email verification URL is missing.")

    password_hasher: PasswordHasher = Argon2PasswordHasher()

    token_service: TokenService = OpaqueTokenService()

    password_policy = PasswordPolicy(
        compromised_passwords=frozenset(),
    )

    unit_of_work_factory = SQLAlchemyUnitOfWork

    email_sender = get_email_sender()

    return RegisterUser(
        unit_of_work_factory=unit_of_work_factory,
        password_hasher=password_hasher,
        password_policy=password_policy,
        token_service=token_service,
        email_sender=email_sender,
        email_verification_url=email_verification_url,
    )


def get_login_user() -> LoginUser:

    # 1. Read JWT configuration
    jwt_secret_key = settings.get("JWT_SECRET_KEY")
    jwt_algorithm = settings.get("JWT_ALGORITHM")
    access_token_expire_minutes = settings.get("ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_issuer = settings.get("JWT_ISSUER")
    jwt_audience = settings.get("JWT_AUDIENCE")

    # 2. Validate configuration
    if not all(
        [
            jwt_secret_key,
            jwt_algorithm,
            access_token_expire_minutes,
            jwt_issuer,
            jwt_audience,
        ]
    ):
        raise RuntimeError("JWT configuration is incomplete.")

    try:
        access_token_expire_minutes = int(access_token_expire_minutes)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer.") from exc

    # 3. Create JWT service
    access_token_service = JWTAccessTokenService(
        secret_key=jwt_secret_key,
        algorithm=jwt_algorithm,
        expires_minutes=access_token_expire_minutes,
        issuer=jwt_issuer,
        audience=jwt_audience,
    )

    # 4. Create Login use case
    return LoginUser(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        password_hasher=Argon2PasswordHasher(),
        access_token_service=access_token_service,
        token_service=OpaqueTokenService(),
        access_token_expires_in_seconds=(access_token_expire_minutes * 60),
    )


def get_verify_email() -> VerifyEmail:

    token_service: TokenService = OpaqueTokenService()

    unit_of_work_factory = SQLAlchemyUnitOfWork

    return VerifyEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
    )


def get_resend_verification_email() -> ResendVerificationEmail:

    email_verification_url = settings.get("EMAIL_VERIFICATION_URL")

    if not email_verification_url:
        raise RuntimeError("Email verification URL is missing.")

    token_service: TokenService = OpaqueTokenService()

    email_sender: EmailSender = get_email_sender()

    unit_of_work_factory = SQLAlchemyUnitOfWork

    return ResendVerificationEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        email_sender=email_sender,
        email_verification_url=email_verification_url,
    )


def get_refresh_access_token() -> RefreshAccessToken:

    # 1. Read JWT configuration
    jwt_secret_key = settings.get("JWT_SECRET_KEY")
    jwt_algorithm = settings.get("JWT_ALGORITHM")
    access_token_expire_minutes = settings.get("ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_issuer = settings.get("JWT_ISSUER")
    jwt_audience = settings.get("JWT_AUDIENCE")

    # 2. Validate configuration
    if not all(
        [
            jwt_secret_key,
            jwt_algorithm,
            access_token_expire_minutes,
            jwt_issuer,
            jwt_audience,
        ]
    ):
        raise RuntimeError("JWT configuration is incomplete.")

    # 3. Convert expiration to integer
    try:
        access_token_expire_minutes = int(access_token_expire_minutes)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer.") from exc

    if access_token_expire_minutes <= 0:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")

    # 4. Create JWT service
    access_token_service = JWTAccessTokenService(
        secret_key=jwt_secret_key,
        algorithm=jwt_algorithm,
        expires_minutes=access_token_expire_minutes,
        issuer=jwt_issuer,
        audience=jwt_audience,
    )

    # 5. Create RefreshAccessToken use case
    return RefreshAccessToken(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_service=OpaqueTokenService(),
        access_token_service=access_token_service,
        access_token_expires_in_seconds=(access_token_expire_minutes * 60),
    )


def get_logout_user() -> LogoutUser:

    return LogoutUser(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_service=OpaqueTokenService(),
    )


def get_authenticate_user() -> AuthenticateUser:

    # 1. Read JWT configuration
    jwt_secret_key = settings.get("JWT_SECRET_KEY")
    jwt_algorithm = settings.get("JWT_ALGORITHM")
    access_token_expire_minutes = settings.get("ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_issuer = settings.get("JWT_ISSUER")
    jwt_audience = settings.get("JWT_AUDIENCE")

    # 2. Validate configuration
    if not all(
        [
            jwt_secret_key,
            jwt_algorithm,
            access_token_expire_minutes,
            jwt_issuer,
            jwt_audience,
        ]
    ):
        raise RuntimeError("JWT configuration is incomplete.")

    # 3. Convert expiration
    try:
        access_token_expire_minutes = int(access_token_expire_minutes)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer.") from exc

    if access_token_expire_minutes <= 0:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")

    # 4. Create JWT service
    access_token_service = JWTAccessTokenService(
        secret_key=jwt_secret_key,
        algorithm=jwt_algorithm,
        expires_minutes=access_token_expire_minutes,
        issuer=jwt_issuer,
        audience=jwt_audience,
    )

    # 5. Create authentication use case
    return AuthenticateUser(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        access_token_service=access_token_service,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    use_case: AuthenticateUser = Depends(get_authenticate_user),
) -> AuthenticateUserOutput:

    # 1. Check whether Bearer credentials exist
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Convert JWT into application input
    data = AuthenticateUserInput(
        access_token=credentials.credentials,
    )

    # 3. Execute authentication
    try:
        return use_case.execute(data)

    # 4. Invalid or expired JWT/session
    except InvalidAccessTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # 5. Account is inactive or email is unverified
    except (
        InactiveUserError,
        EmailNotVerifiedError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


def get_forgot_password() -> ForgotPassword:

    # 1. Read password reset URL configuration
    try:
        password_reset_url = settings["PASSWORD_RESET_URL"]

    except KeyError as exc:
        raise RuntimeError("PASSWORD_RESET_URL is not configured.") from exc

    if not password_reset_url:
        raise RuntimeError("PASSWORD_RESET_URL cannot be empty.")

    # 2. Create ForgotPassword use case
    return ForgotPassword(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_service=OpaqueTokenService(),
        email_sender=get_email_sender(),
        password_reset_url=password_reset_url,
    )


def get_reset_password() -> ResetPassword:

    return ResetPassword(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_service=OpaqueTokenService(),
        password_hasher=Argon2PasswordHasher(),
    )


def get_validate_password_reset_token() -> ValidatePasswordResetToken:

    return ValidatePasswordResetToken(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_service=OpaqueTokenService(),
    )


def get_create_organization() -> CreateOrganization:

    return CreateOrganization(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
    )


def get_resolve_organization_context() -> ResolveOrganizationContext:

    return ResolveOrganizationContext(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
    )


def get_organization_context(
    organization_id: UUID = Header(
        ...,
        alias="X-Organization-ID",
    ),
    current_user: AuthenticateUserOutput = Depends(get_current_user),
    use_case: ResolveOrganizationContext = Depends(get_resolve_organization_context),
) -> OrganizationContext:

    try:
        return use_case.execute(
            user_id=current_user.user_id,
            organization_id=organization_id,
        )

    except InvalidOrganizationContextError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization access denied.",
        ) from exc


def get_create_invitation() -> CreateInvitation:
    """
    Provide the CreateInvitation application use case.

    Reuses DOC-25 token and email infrastructure,
    DOC-23 authorization, and the existing Unit of Work.
    """

    # 1. Read invitation acceptance URL.
    invitation_acceptance_url = settings.get("INVITATION_ACCEPTANCE_URL")

    if not invitation_acceptance_url:
        raise RuntimeError("INVITATION_ACCEPTANCE_URL is not configured.")

    # 2. Read invitation lifetime.
    try:
        expiration_days = int(settings.get("INVITATION_EXPIRES_IN_DAYS", "7"))

    except (TypeError, ValueError) as exc:
        raise RuntimeError("INVITATION_EXPIRES_IN_DAYS must be an integer.") from exc

    if expiration_days <= 0:
        raise RuntimeError("INVITATION_EXPIRES_IN_DAYS must be positive.")

    # 3. Reuse the existing secure token infrastructure.
    token_manager = InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )

    # 4. Reuse the existing email delivery infrastructure.
    send_invitation_email = SendInvitationEmail(
        email_sender=get_email_sender(),
        token_manager=token_manager,
        invitation_acceptance_url=invitation_acceptance_url,
    )

    # 5. Reuse centralized DOC-23 authorization.
    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    # 6. Construct CreateInvitation.
    return CreateInvitation(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_manager=token_manager,
        send_invitation_email=send_invitation_email,
        permission_checker=permission_checker,
        invitation_lifetime=timedelta(days=expiration_days),
    )


def get_resend_invitation() -> ResendInvitation:
    """
    Provide the ResendInvitation application use case.

    Reuses DOC-25 token and email infrastructure,
    DOC-23 authorization, and the existing Unit of Work.
    """

    # 1. Read invitation acceptance URL.
    invitation_acceptance_url = settings.get("INVITATION_ACCEPTANCE_URL")

    if not invitation_acceptance_url:
        raise RuntimeError("INVITATION_ACCEPTANCE_URL is not configured.")

    # 2. Read invitation lifetime.
    try:
        expiration_days = int(settings.get("INVITATION_EXPIRES_IN_DAYS", "7"))

    except (TypeError, ValueError) as exc:
        raise RuntimeError("INVITATION_EXPIRES_IN_DAYS must be an integer.") from exc

    if expiration_days <= 0:
        raise RuntimeError("INVITATION_EXPIRES_IN_DAYS must be positive.")

    # 3. Reuse secure token infrastructure.
    token_manager = InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )

    # 4. Reuse existing email infrastructure.
    send_invitation_email = SendInvitationEmail(
        email_sender=get_email_sender(),
        token_manager=token_manager,
        invitation_acceptance_url=invitation_acceptance_url,
    )

    # 5. Reuse DOC-23 authorization.
    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    # 6. Construct ResendInvitation.
    return ResendInvitation(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_manager=token_manager,
        send_invitation_email=send_invitation_email,
        permission_checker=permission_checker,
        invitation_lifetime=timedelta(days=expiration_days),
    )


def get_revoke_invitation() -> RevokeInvitation:
    """
    Provide the RevokeInvitation application use case.

    Reuses DOC-23 authorization and the existing Unit of Work.
    """

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    return RevokeInvitation(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        permission_checker=permission_checker,
    )


def get_accept_invitation() -> AcceptInvitation:
    """
    Provide the AcceptInvitation application use case.

    Reuses:
        - DOC-25 invitation token infrastructure.
        - Existing SQLAlchemy Unit of Work.
        - Existing invitation and membership repositories.
    """

    # 1. Create the existing opaque token service.
    token_service = OpaqueTokenService()

    # 2. Create the invitation token manager.
    token_manager = InvitationTokenManager(
        token_service=token_service,
    )

    # 3. Create the AcceptInvitation use case.
    return AcceptInvitation(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        token_manager=token_manager,
    )


# ============================================================
# ORGANIZATION MEMBER MANAGEMENT
# ============================================================


def get_list_organization_members() -> ListOrganizationMembers:
    """
    Provide the ListOrganizationMembers use case.
    """

    return ListOrganizationMembers(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
    )


def get_organization_member() -> GetOrganizationMember:

    return GetOrganizationMember(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
    )


def get_list_pending_invitations() -> ListPendingInvitations:

    return ListPendingInvitations(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
    )


def get_update_member_role() -> UpdateMemberRole:
    """
    Provide the UpdateMemberRole use case.
    """

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    return UpdateMemberRole(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        permission_checker=permission_checker,
    )


def get_remove_organization_member() -> RemoveOrganizationMember:

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
    )

    return RemoveOrganizationMember(
        unit_of_work_factory=SQLAlchemyUnitOfWork,
        permission_checker=permission_checker,
    )
