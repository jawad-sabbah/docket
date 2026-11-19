from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class EmailVerificationTokenRepository(Protocol):
    def add(self, token: EmailVerificationToken) -> None: ...

    def get_by_hash(self, token_hash: str) -> EmailVerificationToken | None: ...

    def get_by_hash_for_update(
        self,
        token_hash: str,
    ) -> EmailVerificationToken | None: ...

    def update(self, token: EmailVerificationToken) -> None: ...

    def revoke_unused_for_user(
        self,
        user_id: UUID,
        email: EmailAddress,
        revoked_at: datetime,
    ) -> None: ...
