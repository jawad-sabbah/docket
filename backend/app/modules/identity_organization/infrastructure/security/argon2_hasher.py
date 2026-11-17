from argon2 import PasswordHasher as Argon2Engine
from argon2.exceptions import VerificationError
from argon2.low_level import Type


class Argon2PasswordHasher:
    def __init__(self):
        self._hasher = Argon2Engine(
            time_cost=2,
            memory_cost=19456,
            parallelism=1,
            hash_len=32,
            salt_len=16,
            type=Type.ID,
        )

    def hash_password(self, password: str) -> str:

        return self._hasher.hash(password)

    def verify_password(
        self,
        password: str,
        password_hash: str,
    ) -> bool:

        try:
            return self._hasher.verify(
                password_hash,
                password,
            )

        except VerificationError:
            return False

    def needs_rehash(self, password_hash: str) -> bool:

        try:
            return self._hasher.check_needs_rehash(password_hash)

        except VerificationError:
            return True
