from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


@dataclass(eq=False)
class EmailVerificationToken:
    id: UUID
    user_id: UUID
    email: EmailAddress
    token_hash: str
    expires_at: datetime
    created_at: datetime
    used_at: datetime | None = None
    revoked_at: datetime | None = None
