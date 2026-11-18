
from collections.abc import Callable
from datetime import datetime, timezone

from app.modules.identity_organization.application.dto.auth_dto import (
    VerifyEmailInput,
    VerifyEmailOutput,
)

from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)

from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)

from app.modules.identity_organization.domain.exceptions import (
    InvalidVerificationTokenError,
)


class VerifyEmail:

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
    ):
        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service

    def execute(
        self,
        data: VerifyEmailInput,
    ) -> VerifyEmailOutput:

        # 1. Validate the submitted token
        if not isinstance(data.token, str) or not data.token:
            raise InvalidVerificationTokenError(
                "Verification token is invalid or expired."
            )

        # 2. Hash the submitted token
        token_hash = self._token_service.hash_token(data.token)

        now = datetime.now(timezone.utc)

        # 3. Start database transaction
        with self._unit_of_work_factory() as uow:

            # 4. Retrieve and lock the token
            token = uow.email_verification_tokens.get_by_hash_for_update(
                token_hash
            )

            if token is None:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 5. Check whether the token was already used
            if token.used_at is not None:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 6. Check whether the token was revoked
            if token.revoked_at is not None:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 7. Check expiration
            expires_at = token.expires_at

            # SQLite may return naive datetimes in tests.
            # PostgreSQL TIMESTAMPTZ returns timezone-aware datetimes.
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(
                    tzinfo=timezone.utc
                )

            if expires_at <= now:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 8. Retrieve associated user
            user = uow.users.get_by_id(token.user_id)

            if user is None:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 9. Ensure the token belongs to the user's current email
            if user.email.value != token.email.value:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 10. Prevent redundant verification
            if user.email_verified_at is not None:
                raise InvalidVerificationTokenError(
                    "Verification token is invalid or expired."
                )

            # 11. Verify the user's email
            user.email_verified_at = now
            user.updated_at = now

            # 12. Mark the token as used
            token.used_at = now

            # 13. Update both records
            uow.users.update(user)

            uow.email_verification_tokens.update(token)

            # 14. Commit both changes atomically
            uow.commit()

        # 15. Return verification result
        return VerifyEmailOutput(
            user_id=user.id,
            email=user.email.value,
            email_verified_at=user.email_verified_at,
        )
