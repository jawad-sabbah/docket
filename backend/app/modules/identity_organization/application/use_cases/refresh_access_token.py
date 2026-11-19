from collections.abc import Callable
from datetime import datetime, timezone
from math import ceil

from app.modules.identity_organization.application.dto.auth_dto import (
    RefreshAccessTokenInput,
    RefreshAccessTokenOutput,
)
from app.modules.identity_organization.application.interfaces.access_token_service import (
    AccessTokenService,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)

from app.modules.identity_organization.application.exceptions import (
    InvalidRefreshTokenError
)


class RefreshAccessToken:
    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
        access_token_service: AccessTokenService,
        access_token_expires_in_seconds: int,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service
        self._access_token_service = access_token_service
        self._access_token_expires_in_seconds = access_token_expires_in_seconds

    def execute(
        self,
        data: RefreshAccessTokenInput,
    ) -> RefreshAccessTokenOutput:

        # 1. Hash the incoming refresh token
        token_hash = self._token_service.hash_token(data.refresh_token)

        account_error = None

        # 2. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 3. Find and lock the session using the refresh token hash
            session = uow.auth_session.get_by_refresh_token_hash_for_update(token_hash)

            if session is None:
                raise InvalidRefreshTokenError("Refresh token is invalid or expired.")

            # 4. Validate session
            now = datetime.now(timezone.utc)

            if not session.is_valid_at(now):
                raise InvalidRefreshTokenError("Refresh token is invalid or expired.")

            # 5. Retrieve the session owner
            user = uow.users.get_by_id(session.user_id)

            if user is None:
                raise InvalidRefreshTokenError("Refresh token is invalid or expired.")

            # 6. Check account status
            if not user.is_active:
                session.revoke(now)

                uow.auth_session.update(session)
                uow.commit()

                account_error = InactiveUserError(
                    "Your account is inactive. Please contact support."
                )

            elif user.email_verified_at is None:
                session.revoke(now)

                uow.auth_session.update(session)
                uow.commit()

                account_error = EmailNotVerifiedError(
                    "Please verify your email address before signing in."
                )

            else:
                # 7. Generate a new raw refresh token
                new_refresh_token = self._token_service.generate_token()

                # 8. Hash the new refresh token
                new_refresh_token_hash = self._token_service.hash_token(
                    new_refresh_token
                )

                # 9. Rotate the session refresh token
                session.rotate_refresh_token(
                    new_token_hash=new_refresh_token_hash,
                    now=now,
                )

                # 10. Update the session
                uow.auth_session.update(session)

                # 11. Generate a new access JWT
                access_token = self._access_token_service.generate(
                    user_id=user.id,
                    session_id=session.id,
                )

                # 12. Calculate remaining session lifetime
                refresh_token_expires_in = max(
                    1,
                    ceil((session.expires_at - now).total_seconds()),
                )

                # 13. Commit transaction
                uow.commit()

        # 14. Raise account error after persisting revocation
        if account_error is not None:
            raise account_error

        # 15. Return new authentication tokens
        return RefreshAccessTokenOutput(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=self._access_token_expires_in_seconds,
            refresh_token_expires_in=refresh_token_expires_in,
        )
