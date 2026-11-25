from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken,
)


class PasswordResetTokenRepository(Protocol):
    def save(
        self,
        token: PasswordResetToken,
    ) -> None: ...

    def get_by_token_hash(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None: ...

    def get_by_token_hash_for_update(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None: ...

    def revoke_unused_for_user(
        self,
        user_id: UUID,
        revoked_at: datetime,
    ) -> None: ...

    def update(
        self,
        token: PasswordResetToken,
    ) -> None: ...
