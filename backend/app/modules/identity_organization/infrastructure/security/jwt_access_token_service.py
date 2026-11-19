from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt


class JWTAccessTokenService:
    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        expires_minutes: int,
        issuer: str,
        audience: str,
    ):

        if not secret_key or len(secret_key.encode("utf-8")) < 32:
            raise ValueError("JWT secret must contain at least 32 bytes.")

        if algorithm != "HS256":
            raise ValueError("Only HS256 is currently supported.")

        if expires_minutes <= 0:
            raise ValueError("Access token expiration must be positive.")

        if not issuer or not audience:
            raise ValueError("JWT issuer and audience are required.")

        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expires_minutes = expires_minutes
        self._issuer = issuer
        self._audience = audience

    def generate(
        self,
        user_id: UUID,
        session_id: UUID,
    ) -> str:

        # 1. Get current UTC time
        now = datetime.now(timezone.utc)

        # 2. Calculate expiration
        expires_at = now + timedelta(minutes=self._expires_minutes)

        # 3. Create JWT payload
        payload = {
            "sub": str(user_id),  # user_id
            "sid": str(session_id),  # session_id
            "jti": str(uuid4()),
            "iss": self._issuer,
            "aud": self._audience,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
            "token_type": "access",
        }

        # 4. Sign and generate JWT
        access_token = jwt.encode(
            payload,
            self._secret_key,
            algorithm=self._algorithm,
        )

        return access_token
