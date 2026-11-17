from typing import Protocol

# The Application layer doesn't need to know which hashing library we use.
# So in infrastrcutre we can use -aragon- bcrypt any algorithm we need


class PasswordHasher(Protocol):
    def hash_password(self, password: str) -> str: ...

    def verify_password(
        self,
        password: str,
        password_hash: str,
    ) -> bool: ...
