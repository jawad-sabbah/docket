from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
    ResendVerificationEmailInput,
    ResendVerificationEmailOutput,
)
from app.modules.identity_organization.application.exceptions import EmailDeliveryError
from app.modules.identity_organization.application.interfaces.email_sender import (
    EmailSender,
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
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class ResendVerificationEmail:
    VERIFICATION_TOKEN_EXPIRY = timedelta(hours=24)

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
        email_sender: EmailSender,
        email_verification_url: str,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service
        self._email_verification_url = email_verification_url
        self._email_sender = email_sender

    def execute(
        self, data: ResendVerificationEmailInput
    ) -> ResendVerificationEmailOutput:

        # 1- Normalize the email
        email = EmailAddress(data.email)

        # 2- start with db transaction
        with self._unit_of_work_factory() as uow:
            # 3- find the user
            user = uow.users.get_by_email(email)

            # 4. Check whether user exists and email is unverified
            if user is None or user.email_verified_at is not None:
                return ResendVerificationEmailOutput(
                    message="If an eligible account exists, a verification email will be sent."
                )

            # 5. Revoke previous unused verification tokens
            now = datetime.now(timezone.utc)

            uow.email_verification_tokens.revoke_unused_for_user(
                user_id=user.id,
                email=user.email,
                revoked_at=now,
            )

            # 6. Generate the raw token
            raw_token = self._token_service.generate_token()

            # 7. Hash the token
            token_hash = self._token_service.hash_token(raw_token)

            # 8. create the verification token record , and use hashed token in record then db
            verification_token = EmailVerificationToken(
                id=uuid4(),
                user_id=user.id,
                email=email,
                token_hash=token_hash,
                expires_at=now + self.VERIFICATION_TOKEN_EXPIRY,
                created_at=now,
            )

            # 8. add record to db
            uow.email_verification_tokens.add(verification_token)

            # 9. Commit
            uow.commit()

            # 10. Construct verification URL
            verification_query = urlencode(
                {
                    "token": raw_token,
                    "email": email.value,
                }
            )

        verification_url = f"{self._email_verification_url}?{verification_query}"
        # 11. Send verification email
        try:
            self._email_sender.send_verification_email(
                recipient=email,
                verification_url=verification_url,
            )

        except EmailDeliveryError:
            # Account and token remain saved.
            # Do not expose delivery status to the requester.
            pass

        # 12. Return generic response
        return ResendVerificationEmailOutput(
            message="If an eligible account exists, a verification email will be sent."
        )
