from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
    LoginUserInput,
    LoginUserOutput,
)
from app.modules.identity_organization.application.interfaces.access_token_service import (
    AccessTokenService,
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
from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidCredentialsError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class LoginUser:
    REFRESH_TOKEN_EXPIRY = timedelta(days=30)

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        password_hasher: PasswordHasher,
        access_token_service: AccessTokenService,
        token_service: TokenService,
        access_token_expires_in_seconds: int,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._password_hasher = password_hasher
        self._access_token_service = access_token_service
        self._token_service = token_service
        self._access_token_expires_in_seconds = access_token_expires_in_seconds

    def execute(self, data: LoginUserInput) -> LoginUserOutput:

        # 1.normalize the incoming email
        email = EmailAddress(data.email)

        #  2. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 3. get the user from db
            user = uow.users.get_by_email(email)
            if user is None:
                raise InvalidCredentialsError("Invalid email or password.")

            # 4. verify the password of user , with incoming password
            is_password_valid = self._password_hasher.verify_password(
                data.password,
                user.password_hash,
            )

            if not is_password_valid:
                raise InvalidCredentialsError("Invalid email or password.")
            # 5. check user is not active
            if user.is_active is False:
                raise InactiveUserError(
                    "Your account is inactive. Please contact support."
                )

            # 6. check user is not verfied
            if user.email_verified_at is None:
                raise EmailNotVerifiedError(
                    "Please verify your email address before signing in."
                )

            # 7. Generate session ID
            session_id = uuid4()

            # 8. Generate raw refresh token
            raw_refresh_token = self._token_service.generate_token()

            # 9. Hash refresh token
            refresh_token_hash = self._token_service.hash_token(raw_refresh_token)

            # 10. Get current UTC time
            now = datetime.now(timezone.utc)

            # 11. Create authentication session
            auth_session = AuthSession(
                id=session_id,
                user_id=user.id,
                refresh_token_hash=refresh_token_hash,
                expires_at=now + self.REFRESH_TOKEN_EXPIRY,
                created_at=now,
            )

            # 12. Save authentication session
            uow.auth_session.save(auth_session)

            # 13. Generate JWT access token
            access_token = self._access_token_service.generate(
                user_id=user.id,
                session_id=session_id,
            )

            # 14. Commit transaction
            uow.commit()

        return LoginUserOutput(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=self._access_token_expires_in_seconds,
            user_id=user.id,
            full_name=user.full_name,
            email=user.email.value,
        )
