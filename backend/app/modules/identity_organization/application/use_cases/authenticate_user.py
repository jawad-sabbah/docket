from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserInput,
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.application.interfaces.access_token_service import (
    AccessTokenService,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)


class AuthenticateUser:
    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        access_token_service: AccessTokenService,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._access_token_service = access_token_service

    def execute(
        self,
        data: AuthenticateUserInput,
    ) -> AuthenticateUserOutput:

        # 1. Verify access JWT
        payload = self._access_token_service.verify(data.access_token)

        # 2. Extract user ID and session ID
        try:
            user_id = UUID(payload["sub"])
            session_id = UUID(payload["sid"])

        except (KeyError, TypeError, ValueError) as exc:
            raise InvalidAccessTokenError(
                "Access token is invalid or expired."
            ) from exc

        # 3. Get current UTC time
        now = datetime.now(timezone.utc)

        # 4. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 5. Find authentication session
            session = uow.auth_session.get_by_id(session_id)

            # 6. Validate session existence and ownership
            if session is None or session.user_id != user_id:
                raise InvalidAccessTokenError("Access token is invalid or expired.")

            # 7. Check session expiration and revocation
            if not session.is_valid_at(now):
                raise InvalidAccessTokenError("Access token is invalid or expired.")

            # 8. Retrieve user
            user = uow.users.get_by_id(user_id)

            if user is None:
                raise InvalidAccessTokenError("Access token is invalid or expired.")

            # 9. Check account activation
            if not user.is_active:
                raise InactiveUserError(
                    "Your account is inactive. Please contact support."
                )

            # 10. Check email verification
            if user.email_verified_at is None:
                raise EmailNotVerifiedError(
                    "Please verify your email address before signing in."
                )

            # 11. Return authenticated user information
            return AuthenticateUserOutput(
                user_id=user.id,
                session_id=session.id,
                full_name=user.full_name,
                email=user.email.value,
            )
