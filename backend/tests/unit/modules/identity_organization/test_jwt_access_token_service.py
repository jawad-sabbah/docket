from datetime import datetime, timezone
from uuid import uuid4

import jwt
import pytest

from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.infrastructure.security.jwt_access_token_service import (
    JWTAccessTokenService,
)

SECRET_KEY = "test-secret-key-that-is-at-least-32-bytes"
ALGORITHM = "HS256"
EXPIRES_MINUTES = 15
ISSUER = "docket"
AUDIENCE = "docket-api"


# helper signed token
def create_signed_token(
    payload_overrides=None,
    remove_claims=(),
):

    now = int(datetime.now(timezone.utc).timestamp())

    payload = {
        "sub": str(uuid4()),
        "sid": str(uuid4()),
        "jti": str(uuid4()),
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 900,
        "token_type": "access",
    }

    if payload_overrides:
        payload.update(payload_overrides)

    for claim in remove_claims:
        payload.pop(claim, None)

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


@pytest.fixture
def jwt_service():

    return JWTAccessTokenService(
        secret_key=SECRET_KEY,
        algorithm=ALGORITHM,
        expires_minutes=EXPIRES_MINUTES,
        issuer=ISSUER,
        audience=AUDIENCE,
    )


@pytest.fixture
def user_id():
    return uuid4()


@pytest.fixture
def session_id():
    return uuid4()


def decode_token(token):

    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=AUDIENCE,
    )


# TEST 1: Successful JWT generation
def test_generate_access_token(jwt_service, user_id, session_id):

    token = jwt_service.generate(
        user_id=user_id,
        session_id=session_id,
    )

    assert isinstance(token, str)
    assert len(token) > 0

    # Verify signature and standard claims
    payload = decode_token(token)

    assert payload is not None


# TEST 2: Correct user ID
def test_access_token_contains_user_id(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = decode_token(token)

    assert payload["sub"] == str(user_id)


# TEST 3: Correct session ID
def test_access_token_contains_session_id(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = decode_token(token)

    assert payload["sid"] == str(session_id)


# TEST 4: Correct issuer and audience
def test_access_token_contains_issuer_and_audience(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = decode_token(token)

    assert payload["iss"] == ISSUER
    assert payload["aud"] == AUDIENCE


# TEST 5: Correct expiration
def test_access_token_expires_after_15_minutes(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = decode_token(token)

    issued_at = payload["iat"]
    expires_at = payload["exp"]

    assert expires_at - issued_at == 15 * 60


# TEST 6: Correct token type
def test_access_token_has_access_type(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = decode_token(token)

    assert payload["token_type"] == "access"


# TEST 7: Unique JWT ID
def test_generated_tokens_have_unique_jti(
    jwt_service,
    user_id,
    session_id,
):

    first_token = jwt_service.generate(user_id, session_id)

    second_token = jwt_service.generate(user_id, session_id)

    first_payload = decode_token(first_token)
    second_payload = decode_token(second_token)

    assert first_payload["jti"] != second_payload["jti"]


# TEST 8: Invalid secret
def test_invalid_secret_rejected():

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key="",
            algorithm=ALGORITHM,
            expires_minutes=15,
            issuer=ISSUER,
            audience=AUDIENCE,
        )


# TEST 9: Short secret rejected
def test_short_secret_rejected():

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key="short-secret",
            algorithm=ALGORITHM,
            expires_minutes=15,
            issuer=ISSUER,
            audience=AUDIENCE,
        )


# TEST 10: Unsupported algorithm rejected
def test_unsupported_algorithm_rejected():

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key=SECRET_KEY,
            algorithm="HS512",
            expires_minutes=15,
            issuer=ISSUER,
            audience=AUDIENCE,
        )


# TEST 11: Invalid expiration rejected
@pytest.mark.parametrize(
    "expiration",
    [0, -1, -15],
)
def test_invalid_expiration_rejected(expiration):

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key=SECRET_KEY,
            algorithm=ALGORITHM,
            expires_minutes=expiration,
            issuer=ISSUER,
            audience=AUDIENCE,
        )


# TEST 12: Missing issuer rejected
def test_missing_issuer_rejected():

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key=SECRET_KEY,
            algorithm=ALGORITHM,
            expires_minutes=15,
            issuer="",
            audience=AUDIENCE,
        )


# TEST 13: Missing audience rejected
def test_missing_audience_rejected():

    with pytest.raises(ValueError):
        JWTAccessTokenService(
            secret_key=SECRET_KEY,
            algorithm=ALGORITHM,
            expires_minutes=15,
            issuer=ISSUER,
            audience="",
        )


# TEST 14: Invalid signature rejected
def test_invalid_signature_rejected(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    wrong_secret = "another-secret-key-that-is-also-32-bytes"

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(
            token,
            wrong_secret,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
        )


# TEST 15: Successfully verify generated token
def test_verify_generated_access_token(
    jwt_service,
    user_id,
    session_id,
):

    token = jwt_service.generate(user_id, session_id)

    payload = jwt_service.verify(token)

    assert payload["sub"] == str(user_id)
    assert payload["sid"] == str(session_id)
    assert payload["token_type"] == "access"


# TEST 16: Invalid signature
def test_verify_invalid_signature(jwt_service):

    jwt_service.generate(uuid4(), uuid4())

    tampered_token = jwt.encode(
        {"sub": "different-user"},
        "another-secret-key-that-is-at-least-32-bytes",
        algorithm=ALGORITHM,
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(tampered_token)


# TEST 17: Expired token
def test_verify_expired_token(jwt_service):

    now = int(datetime.now(timezone.utc).timestamp())

    token = create_signed_token(
        {
            "exp": now - 60,
            "iat": now - 120,
        }
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 18: Wrong issuer
def test_verify_wrong_issuer(jwt_service):

    token = create_signed_token(
        {
            "iss": "another-application",
        }
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 19: Wrong audience
def test_verify_wrong_audience(jwt_service):

    token = create_signed_token(
        {
            "aud": "another-api",
        }
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 20: Missing required claim
def test_verify_missing_required_claim(jwt_service):

    token = create_signed_token(remove_claims=("sid",))

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 21: Wrong token type
def test_verify_wrong_token_type(jwt_service):

    token = create_signed_token(
        {
            "token_type": "refresh",
        }
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 22: Malformed token
def test_verify_malformed_token(jwt_service):

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify("this-is-not-a-jwt")


# TEST 23: Invalid user UUID
def test_verify_invalid_user_uuid(jwt_service):

    token = create_signed_token(
        {
            "sub": "not-a-valid-uuid",
        }
    )

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify(token)


# TEST 24: Empty token
def test_verify_empty_token(jwt_service):

    with pytest.raises(InvalidAccessTokenError):
        jwt_service.verify("")
