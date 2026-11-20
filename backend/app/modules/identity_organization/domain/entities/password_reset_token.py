from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class PasswordResetToken:
    id: UUID
    user_id: UUID

    token_hash: str

    expires_at: datetime
    created_at: datetime

    used_at: datetime | None = None
    revoked_at: datetime | None = None

    def is_valid_at(self, now: datetime) -> bool:

        return (
            self.used_at is None and self.revoked_at is None and self.expires_at > now
        )

    def mark_used(self, now: datetime) -> None:

        if not self.is_valid_at(now):
            raise ValueError(
                "Cannot use an expired, revoked or already used password reset token."
            )

        self.used_at = now

    def revoke(self, now: datetime) -> None:

        if self.used_at is None and self.revoked_at is None:
            self.revoked_at = now
