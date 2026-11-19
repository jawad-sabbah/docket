from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class AuthSession:
    id: UUID
    user_id: UUID

    refresh_token_hash: str

    expires_at: datetime
    created_at: datetime

    user_agent: str | None = None
    ip_address: str | None = None

    last_used_at: datetime | None = None
    revoked_at: datetime | None = None

    def is_valid_at(self, now: datetime) -> bool:

        return self.revoked_at is None and self.expires_at > now

    def rotate_refresh_token(
        self,
        new_token_hash: str,
        now: datetime,
    ) -> None:

        if not self.is_valid_at(now):
            raise ValueError("Cannot rotate an expired or revoked session.")

        if not new_token_hash:
            raise ValueError("Refresh token hash cannot be empty.")

        self.refresh_token_hash = new_token_hash
        self.last_used_at = now

    def revoke(self, now: datetime) -> None:

        if self.revoked_at is None:
            self.revoked_at = now
