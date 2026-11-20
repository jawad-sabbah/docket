from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
    ForgotPasswordInput,
    ForgotPasswordOutput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class ForgotPassword:
    PASSWORD_RESET_TOKEN_EXPIRY = timedelta(hours=1)

    GENERIC_MESSAGE = (
        "If an account with this email exists, "
        "password reset instructions will be sent."
    )

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
        email_sender: EmailSender,
        password_reset_url: str,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service
        self._email_sender = email_sender
        self._password_reset_url = password_reset_url

    def execute(
        self,
        data: ForgotPasswordInput,
    ) -> ForgotPasswordOutput:

        # 1. Normalize email
        email = EmailAddress(data.email)

        raw_reset_token = None

        # 2. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 3. Find user
            user = uow.users.get_by_email(email)

            # 4. Continue only if user exists
            if user is not None:
                # 5. Generate raw reset token
                raw_reset_token = self._token_service.generate_token()

                # 6. Hash reset token
                token_hash = self._token_service.hash_token(raw_reset_token)

                # 7. Get current UTC time
                now = datetime.now(timezone.utc)

                # 8. Revoke previous unused tokens
                uow.password_reset_tokens.revoke_unused_for_user(
                    user_id=user.id,
                    revoked_at=now,
                )

                # 9. Create password reset token entity
                reset_token = PasswordResetToken(
                    id=uuid4(),
                    user_id=user.id,
                    token_hash=token_hash,
                    expires_at=(now + self.PASSWORD_RESET_TOKEN_EXPIRY),
                    created_at=now,
                    used_at=None,
                    revoked_at=None,
                )

                # 10. Save token
                uow.password_reset_tokens.save(reset_token)

                # 11. Commit transaction
                uow.commit()

        # 12. Send email only if account exists
        if raw_reset_token is not None:
            reset_url = (
                f"{self._password_reset_url}?{urlencode({'token': raw_reset_token})}"
            )

            try:
                self._email_sender.send_password_reset_email(
                    recipient=email,
                    reset_url=reset_url,
                )

            except EmailDeliveryError:
                # Keep the token saved.
                # Never expose email delivery status.
                pass

        # 13. Return generic response
        return ForgotPasswordOutput(
            message=self.GENERIC_MESSAGE,
        )
