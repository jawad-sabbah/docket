from app.core.config import settings
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.application.interfaces.password_hasher import (
    PasswordHasher,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.application.use_cases.verify_email import (
    VerifyEmail,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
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
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)

from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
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


def get_verify_email() -> VerifyEmail:

    token_service: TokenService = OpaqueTokenService()

    unit_of_work_factory = SQLAlchemyUnitOfWork

    return VerifyEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
    )


def get_resend_verification_email() -> ResendVerificationEmail:

    email_verification_url = settings.get(
        "EMAIL_VERIFICATION_URL"
    )

    if not email_verification_url:
        raise RuntimeError(
            "Email verification URL is missing."
        )

    token_service: TokenService = OpaqueTokenService()

    email_sender: EmailSender = get_email_sender()

    unit_of_work_factory = SQLAlchemyUnitOfWork

    return ResendVerificationEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        email_sender=email_sender,
        email_verification_url=email_verification_url,
    )