from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.exceptions import (
    InvalidFullNameError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


@dataclass(eq=False)
class User:
    id: UUID
    full_name: str
    email: EmailAddress  # User recive a valid email - using the value_object
    password_hash: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    email_verified_at: datetime | None = None

    def __post_init__(self):

        if not isinstance(self.full_name, str):
            raise InvalidFullNameError("Full name must be a string.")

        normalized_name = self.full_name.strip()

        if not normalized_name:
            raise InvalidFullNameError("Full name cannot be empty.")

        if len(normalized_name) > 150:
            raise InvalidFullNameError("Full name cannot exceed 150 characters.")

        self.full_name = normalized_name

        if not isinstance(self.email, EmailAddress):
            raise TypeError("Email must be an EmailAddress object.")

    def __eq__(self, other: object) -> bool:

        if not isinstance(other, User):
            return NotImplemented

        return self.id == other.id

    def __hash__(self):
        return hash(self.id)
