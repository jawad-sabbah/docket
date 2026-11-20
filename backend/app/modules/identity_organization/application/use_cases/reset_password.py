from collections.abc import Callable
from datetime import datetime, timezone

from app.modules.identity_organization.application.dto.auth_dto import (
    ResetPasswordInput,
    ResetPasswordOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidPasswordResetTokenError,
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


class ResetPassword:
    SUCCESS_MESSAGE = "Your password has been reset successfully. You can now sign in."

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
        password_hasher: PasswordHasher,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service
        self._password_hasher = password_hasher

    def execute(
        self,
        data: ResetPasswordInput,
    ) -> ResetPasswordOutput:

        # 1. Hash the incoming reset token
        token_hash = self._token_service.hash_token(data.token)

        # 2. Get current UTC time
        now = datetime.now(timezone.utc)

        # 3. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 4. Retrieve and lock reset token
            reset_token = uow.password_reset_tokens.get_by_token_hash_for_update(
                token_hash
            )

            # 5. Validate reset token
            if reset_token is None or not reset_token.is_valid_at(now):
                raise InvalidPasswordResetTokenError(
                    "Password reset token is invalid or expired."
                )

            # 6. Retrieve token owner
            user = uow.users.get_by_id(reset_token.user_id)

            if user is None:
                raise InvalidPasswordResetTokenError(
                    "Password reset token is invalid or expired."
                )

            # 7. Hash the new password
            new_password_hash = self._password_hasher.hash_password(data.new_password)

            # 8. Update user password
            user.password_hash = new_password_hash
            user.updated_at = now

            uow.users.update(user)

            # 9. Mark current reset token as used
            reset_token.mark_used(now)

            uow.password_reset_tokens.update(reset_token)

            # 10. Revoke other unused reset tokens
            uow.password_reset_tokens.revoke_unused_for_user(
                user_id=user.id,
                revoked_at=now,
            )

            # 11. Revoke all existing authentication sessions
            uow.auth_session.revoke_all_for_user(
                user_id=user.id,
                revoked_at=now,
            )

            # 12. Commit all changes atomically
            uow.commit()

        # 13. Return success response
        return ResetPasswordOutput(
            message=self.SUCCESS_MESSAGE,
        )
