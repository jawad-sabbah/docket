from collections.abc import Callable
from datetime import datetime, timezone

from app.modules.identity_organization.application.dto.auth_dto import (
    LogoutUserInput,
)
from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)


class LogoutUser:
    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        token_service: TokenService,
    ):

        self._unit_of_work_factory = unit_of_work_factory
        self._token_service = token_service

    def execute(
        self,
        data: LogoutUserInput,
    ) -> None:

        # 1. Check refresh token
        if not data.refresh_token:
            return

        # 2. Hash incoming refresh token
        token_hash = self._token_service.hash_token(data.refresh_token)

        # 3. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 4. Find and lock session using refresh token hash
            session = uow.auth_session.get_by_refresh_token_hash_for_update(token_hash)

            # 5. Session not found: logout remains successful
            if session is None:
                return

            # 6. Already revoked: nothing to change
            if session.revoked_at is not None:
                return

            # 7. Get current UTC time
            now = datetime.now(timezone.utc)

            # 8. Revoke session
            session.revoke(now)

            # 9. Persist session changes
            uow.auth_session.update(session)

            # 10. Commit transaction
            uow.commit()
