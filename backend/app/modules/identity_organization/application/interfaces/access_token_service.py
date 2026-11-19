from typing import Protocol
from uuid import UUID


class AccessTokenService(Protocol):
    def generate(
        self,
        user_id: UUID,
        session_id: UUID,
    ) -> str: ...
