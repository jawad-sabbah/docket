from collections.abc import Collection

from app.modules.identity_organization.domain.exceptions import (
    PasswordPolicyError,
)


class PasswordPolicy:
    MIN_LENGTH = 15
    MAX_LENGTH = 128

    def __init__(self, compromised_passwords: Collection[str]):
        self._compromised_passwords = frozenset(
            password.casefold() for password in compromised_passwords
        )

    def validate(self, password: str) -> None:

        if not isinstance(password, str):
            raise PasswordPolicyError("Password must be a string.")

        if len(password) < self.MIN_LENGTH:
            raise PasswordPolicyError(
                f"Password must contain at least {self.MIN_LENGTH} characters."
            )

        if len(password) > self.MAX_LENGTH:
            raise PasswordPolicyError(
                f"Password cannot exceed {self.MAX_LENGTH} characters."
            )

        if password.casefold() in self._compromised_passwords:
            raise PasswordPolicyError(
                "This password is commonly compromised. Choose another password."
            )
