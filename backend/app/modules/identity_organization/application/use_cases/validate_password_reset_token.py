from collections.abc import Callable
from datetime import datetime, timezone

from app.modules.identity_organization.application.exceptions import (
    InvalidPasswordResetTokenError,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)


class ValidatePasswordResetToken:
    def __init__(
        self,
        *,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
    ):
        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service

    def execute(self, raw_token: str) -> None:

        # 1. Hash the incoming token.
        token_hash = self._token_service.hash_token(raw_token)

        # 2. Get current UTC time.
        now = datetime.now(timezone.utc)

        # 3. Start a read-only database transaction.
        with self._unit_of_work_factory() as uow:
            # 4. Retrieve token without locking or modifying it.
            reset_token = uow.password_reset_tokens.get_by_token_hash(token_hash)

            # 5. Validate token existence, expiration,
            # usage and revocation.
            if reset_token is None or not reset_token.is_valid_at(now):
                raise InvalidPasswordResetTokenError(
                    "Password reset token is invalid or expired."
                )

            # 6. Make sure the token owner still exists.
            user = uow.users.get_by_id(reset_token.user_id)

            if user is None:
                raise InvalidPasswordResetTokenError(
                    "Password reset token is invalid or expired."
                )

        # No commit, password update or token consumption.
