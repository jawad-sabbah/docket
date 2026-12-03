import hmac
from dataclasses import dataclass, field

from app.modules.identity_organization.application.interfaces.token_service import (
    TokenService,
)


@dataclass(frozen=True)
class GeneratedInvitationToken:
    """
    Temporary result containing the raw invitation token
    and its hash.

    The raw token is excluded from the object's representation
    to reduce accidental exposure in logs.
    """

    raw_token: str = field(repr=False)
    token_hash: str


class InvitationTokenManager:
    """
    Manages secure invitation token generation, hashing,
    and verification.

    Reuses the existing TokenService implementation rather
    than introducing another cryptographic implementation.
    """

    def __init__(self, token_service: TokenService):

        self._token_service = token_service

    def generate(self) -> GeneratedInvitationToken:
        """
        Generates a raw token and its corresponding hash.

        The raw token is intended for the invitation email.
        Only the hash should be persisted.
        """

        raw_token = self._token_service.generate_token()

        token_hash = self._token_service.hash_token(raw_token)

        return GeneratedInvitationToken(
            raw_token=raw_token,
            token_hash=token_hash,
        )

    def verify(
        self,
        raw_token: str,
        stored_token_hash: str,
    ) -> bool:
        """
        Verifies a submitted raw token against its stored hash
        using constant-time comparison.
        """

        if (
            not isinstance(raw_token, str)
            or not raw_token
            or not isinstance(stored_token_hash, str)
            or not stored_token_hash
        ):
            return False

        submitted_hash = self._token_service.hash_token(raw_token)

        return hmac.compare_digest(
            submitted_hash,
            stored_token_hash,
        )
