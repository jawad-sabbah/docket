import hashlib
import secrets


class OpaqueTokenService:
    def generate_token(self) -> str:

        return secrets.token_urlsafe(32)

    def hash_token(self, token: str) -> str:

        if not isinstance(token, str) or not token:
            raise ValueError("Token must be a non-empty string.")

        return hashlib.sha256(token.encode("utf-8")).hexdigest()
