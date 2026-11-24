from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
    RegisterUserInput,
    RegisterUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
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
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)
from app.modules.identity_organization.domain.entities.user import User
from app.modules.identity_organization.domain.exceptions import (
    EmailAlreadyRegisteredError,
    EmailVerificationRequiredError,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class RegisterUser:
    VERIFICATION_TOKEN_EXPIRY = timedelta(hours=24)

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        password_hasher: PasswordHasher,
        password_policy: PasswordPolicy,
        token_service: TokenService,
        email_sender: EmailSender,
        email_verification_url: str,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._password_hasher = password_hasher
        self._password_policy = password_policy
        self._token_service = token_service
        self._email_sender = email_sender
        self._email_verification_url = email_verification_url

    def execute(
        self,
        data: RegisterUserInput,
    ) -> RegisterUserOutput:

        # 1. Normalize and validate email
        email = EmailAddress(data.email)

        # 2. Validate password
        self._password_policy.validate(data.password)

        # 3. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 4. Check duplicate email
            existing_user = uow.users.get_by_email(email)

            if existing_user is not None:
                # Account exists but email is not verified.
                if existing_user.email_verified_at is None:
                    raise EmailVerificationRequiredError(
                        "This account exists but requires email verification."
                    )

                # Account already exists and email is verified.
                raise EmailAlreadyRegisteredError(
                    "An account with this email already exists. Please sign in."
                )

            # 5. Hash password
            password_hash = self._password_hasher.hash_password(data.password)

            # 6. Generate verification token and hash
            raw_token = self._token_service.generate_token()

            token_hash = self._token_service.hash_token(raw_token)

            # 7. Generate user ID and timestamps
            now = datetime.now(timezone.utc)

            user_id = uuid4()

            # 8. Create User entity
            user = User(
                id=user_id,
                full_name=data.full_name,
                email=email,
                password_hash=password_hash,
                is_active=True,
                created_at=now,
                updated_at=now,
                email_verified_at=None,
            )

            # 9. Create verification token entity
            verification_token = EmailVerificationToken(
                id=uuid4(),
                user_id=user_id,
                email=email,
                token_hash=token_hash,
                expires_at=now + self.VERIFICATION_TOKEN_EXPIRY,
                created_at=now,
            )

            # 10. Save both records
            uow.users.save(user)

            uow.email_verification_tokens.add(verification_token)

            # 11. Commit both together
            uow.commit()

        # Send the email
        verification_email_sent = False

        verification_query = urlencode(
            {
                "token": raw_token,
                "email": email.value,
            }
        )

        verification_url = f"{self._email_verification_url}?{verification_query}"

        try:
            self._email_sender.send_verification_email(
                recipient=email,
                verification_url=verification_url,
            )

            verification_email_sent = True

        except EmailDeliveryError:
            verification_email_sent = False

        # Email delivery will be added in the next step.
        return RegisterUserOutput(
            id=user.id,
            full_name=user.full_name,
            email=user.email.value,
            is_active=user.is_active,
            email_verified_at=user.email_verified_at,
            verification_email_sent=verification_email_sent,
        )
