import hmac
from dataclasses import dataclass, field

from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
)


@dataclass(frozen=True)
class GeneratedInvitationToken:
    raw_token: str = field(repr=False)
    token_hash: str


class InvitationTokenManager:
    def __init__(self, token_service: TokenService):

        self._token_service = token_service

    # --------------------------------------------------------
    # 1. Generate invitation token
    # --------------------------------------------------------

    def generate(self) -> GeneratedInvitationToken:

        raw_token = self._token_service.generate_token()

        token_hash = self._token_service.hash_token(raw_token)

        return GeneratedInvitationToken(
            raw_token=raw_token,
            token_hash=token_hash,
        )

    # --------------------------------------------------------
    # 2. Hash submitted invitation token
    # --------------------------------------------------------

    def hash_token(self, raw_token: str) -> str:

        if not isinstance(raw_token, str) or not raw_token:
            raise InvalidInvitationTokenError("Invalid invitation token.")

        return self._token_service.hash_token(raw_token)

    # --------------------------------------------------------
    # 3. Verify invitation token
    # --------------------------------------------------------

    def verify(
        self,
        raw_token: str,
        stored_token_hash: str,
    ) -> bool:

        if not isinstance(stored_token_hash, str) or not stored_token_hash:
            return False

        try:
            submitted_hash = self.hash_token(raw_token)

        except InvalidInvitationTokenError:
            return False

        return hmac.compare_digest(
            submitted_hash,
            stored_token_hash,
        )
