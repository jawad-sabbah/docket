from typing import Any, Protocol
from uuid import UUID


class AccessTokenService(Protocol):
    def generate(
        self,
        user_id: UUID,
        session_id: UUID,
    ) -> str: ...

    def verify(self, token: str) -> dict[str, Any]: ...
