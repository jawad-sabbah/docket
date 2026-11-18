from typing import Protocol
from uuid import UUID

from app.modules.identity_organization.domain.entities.user import User
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


class UserRepository(Protocol):
    def save(self, user: User) -> None:  # Self refere to repositiory instant
        ...

    def get_by_email(self, email: EmailAddress) -> User | None: ...

    def get_by_id(self, user_id: UUID) -> User | None: ...

    def update(self, user: User) -> None: ...
