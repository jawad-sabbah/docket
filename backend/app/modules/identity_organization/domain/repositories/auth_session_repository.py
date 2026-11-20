import datetime
from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession,
)


class AuthSessionRepository(Protocol):
    def save(
        self,
        session: AuthSession,
    ) -> None: ...

    def get_by_id(
        self,
        session_id: UUID,
    ) -> AuthSession | None: ...

    def get_by_id_for_update(
        self,
        session_id: UUID,
    ) -> AuthSession | None: ...

    def get_by_refresh_token_hash_for_update(
        self,
        token_hash: str,
    ) -> AuthSession | None: ...

    def update(
        self,
        session: AuthSession,
    ) -> None: ...

    def revoke_all_for_user(
        self,
        user_id: UUID,
        revoked_at: datetime,
    ) -> None:
        ...
