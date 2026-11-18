from app.core.config import settings
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.application.interfaces.password_hasher import (
    PasswordHasher,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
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


def get_register_user() -> RegisterUser:

    password_hasher: PasswordHasher = Argon2PasswordHasher()

    password_policy = PasswordPolicy(
        compromised_passwords=(),
    )

    unit_of_work_factory = SQLAlchemyUnitOfWork

    return RegisterUser(
        unit_of_work_factory=unit_of_work_factory,
        password_hasher=password_hasher,
        password_policy=password_policy,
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
