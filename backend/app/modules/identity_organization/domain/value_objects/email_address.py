import re
from dataclasses import dataclass

from app.modules.identity_organization.domain.exceptions import (
    InvalidEmailAddressError,
)


@dataclass(frozen=True)
class EmailAddress:
    value: str

    def __post_init__(self):

        if not isinstance(self.value, str):
            raise InvalidEmailAddressError("Email address must be a string.")

        normalized_email = self.value.strip().lower()

        if len(normalized_email) > 255:
            raise InvalidEmailAddressError(
                "Email address cannot exceed 255 characters."
            )

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            normalized_email,
        ):
            raise InvalidEmailAddressError("Invalid email address format.")

        object.__setattr__(
            self,
            "value",
            normalized_email,
        )
