from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import jwt

from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)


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

    def verify(
        self,
        token: str,
    ) -> dict[str, Any]:

        # 1. Validate input
        if not isinstance(token, str) or not token:
            raise InvalidAccessTokenError("Access token is invalid or expired.")

        # 2. Decode and verify JWT
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                issuer=self._issuer,
                audience=self._audience,
                options={
                    "require": [
                        "sub",
                        "sid",
                        "jti",
                        "iss",
                        "aud",
                        "iat",
                        "exp",
                        "token_type",
                    ],
                },
            )

        except jwt.InvalidTokenError as exc:
            raise InvalidAccessTokenError(
                "Access token is invalid or expired."
            ) from exc

        # 3. Ensure this is an access token
        if payload.get("token_type") != "access":
            raise InvalidAccessTokenError("Invalid token type.")

        # 4. Validate UUID claims
        for claim in ("sub", "sid", "jti"):
            value = payload.get(claim)

            if not isinstance(value, str):
                raise InvalidAccessTokenError("Access token contains invalid claims.")

            try:
                UUID(value)

            except ValueError as exc:
                raise InvalidAccessTokenError(
                    "Access token contains invalid claims."
                ) from exc

        # 5. Return verified claims
        return payload
