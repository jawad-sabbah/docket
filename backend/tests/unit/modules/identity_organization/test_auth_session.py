from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession,
)


# Helper: Create AuthSession
def create_session(
    expires_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return AuthSession(
        id=uuid4(),
        user_id=uuid4(),
        refresh_token_hash="hashed-refresh-token",
        expires_at=expires_at or now + timedelta(days=30),
        created_at=now,
        user_agent="Chrome on Windows",
        ip_address="127.0.0.1",
        last_used_at=None,
        revoked_at=revoked_at,
    )


# TEST 1: Valid session creation
def test_create_auth_session():

    session = create_session()

    assert session.id is not None
    assert session.user_id is not None
    assert session.refresh_token_hash == "hashed-refresh-token"
    assert session.expires_at is not None
    assert session.created_at is not None
    assert session.user_agent == "Chrome on Windows"
    assert session.ip_address == "127.0.0.1"
    assert session.last_used_at is None
    assert session.revoked_at is None


# TEST 2: Active session is valid
def test_active_session_is_valid():

    now = datetime.now(timezone.utc)

    session = create_session(expires_at=now + timedelta(days=30))

    assert session.is_valid_at(now) is True


# TEST 3: Expired session is invalid
def test_expired_session_is_invalid():

    now = datetime.now(timezone.utc)

    session = create_session(expires_at=now - timedelta(seconds=1))

    assert session.is_valid_at(now) is False


# TEST 4: Revoked session is invalid
def test_revoked_session_is_invalid():

    now = datetime.now(timezone.utc)

    session = create_session(
        revoked_at=now,
    )

    assert session.is_valid_at(now) is False


# TEST 5: Successful refresh token rotation
def test_rotate_refresh_token():

    now = datetime.now(timezone.utc)

    session = create_session()

    original_expiration = session.expires_at

    session.rotate_refresh_token(
        new_token_hash="new-hashed-refresh-token",
        now=now,
    )

    assert session.refresh_token_hash == ("new-hashed-refresh-token")

    assert session.last_used_at == now

    # Absolute session expiration must not change.
    assert session.expires_at == original_expiration


# TEST 6: Cannot rotate an expired session
def test_cannot_rotate_expired_session():

    now = datetime.now(timezone.utc)

    session = create_session(expires_at=now - timedelta(seconds=1))

    with pytest.raises(ValueError):
        session.rotate_refresh_token(
            new_token_hash="new-hash",
            now=now,
        )


# TEST 7: Cannot rotate a revoked session
def test_cannot_rotate_revoked_session():

    now = datetime.now(timezone.utc)

    session = create_session(revoked_at=now - timedelta(minutes=1))

    with pytest.raises(ValueError):
        session.rotate_refresh_token(
            new_token_hash="new-hash",
            now=now,
        )


# TEST 8: Cannot rotate with an empty token hash
def test_cannot_rotate_with_empty_token_hash():

    now = datetime.now(timezone.utc)

    session = create_session()

    with pytest.raises(ValueError):
        session.rotate_refresh_token(
            new_token_hash="",
            now=now,
        )


# TEST 9: Successful session revocation
def test_revoke_session():

    now = datetime.now(timezone.utc)

    session = create_session()

    session.revoke(now)

    assert session.revoked_at == now

    assert session.is_valid_at(now) is False


# TEST 10: Revoking an already revoked session
def test_revoke_already_revoked_session():

    first_revocation = datetime.now(timezone.utc)

    second_revocation = first_revocation + timedelta(minutes=5)

    session = create_session()

    session.revoke(first_revocation)

    session.revoke(second_revocation)

    assert session.revoked_at == first_revocation
