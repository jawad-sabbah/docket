from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken,
)


# Helper: Create PasswordResetToken
def create_password_reset_token(
    expires_at=None,
    used_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return PasswordResetToken(
        id=uuid4(),
        user_id=uuid4(),
        token_hash="hashed-reset-token",
        expires_at=(expires_at if expires_at is not None else now + timedelta(hours=1)),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# TEST 1: Valid token creation
def test_create_password_reset_token():

    token = create_password_reset_token()

    assert token.id is not None
    assert token.user_id is not None
    assert token.token_hash == "hashed-reset-token"
    assert token.expires_at is not None
    assert token.created_at is not None
    assert token.used_at is None
    assert token.revoked_at is None


# TEST 2: Active token is valid
def test_active_password_reset_token_is_valid():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        expires_at=now + timedelta(hours=1),
    )

    assert token.is_valid_at(now) is True


# TEST 3: Expired token is invalid
def test_expired_password_reset_token_is_invalid():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        expires_at=now - timedelta(seconds=1),
    )

    assert token.is_valid_at(now) is False


# TEST 4: Token at exact expiration time is invalid
def test_password_reset_token_at_expiration_is_invalid():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        expires_at=now,
    )

    assert token.is_valid_at(now) is False


# TEST 5: Used token is invalid
def test_used_password_reset_token_is_invalid():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        used_at=now,
    )

    assert token.is_valid_at(now) is False


# TEST 6: Revoked token is invalid
def test_revoked_password_reset_token_is_invalid():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        revoked_at=now,
    )

    assert token.is_valid_at(now) is False


# TEST 7: Successfully mark token as used
def test_mark_password_reset_token_used():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token()

    token.mark_used(now)

    assert token.used_at == now

    assert token.is_valid_at(now) is False


# TEST 8: Cannot use an expired token
def test_cannot_mark_expired_token_as_used():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        expires_at=now - timedelta(seconds=1),
    )

    with pytest.raises(ValueError):
        token.mark_used(now)


# TEST 9: Cannot use a revoked token
def test_cannot_mark_revoked_token_as_used():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        revoked_at=now - timedelta(minutes=5),
    )

    with pytest.raises(ValueError):
        token.mark_used(now)


# TEST 10: Cannot use an already used token
def test_cannot_mark_already_used_token_as_used():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token(
        used_at=now - timedelta(minutes=5),
    )

    with pytest.raises(ValueError):
        token.mark_used(now)


# TEST 11: Successfully revoke unused token
def test_revoke_password_reset_token():

    now = datetime.now(timezone.utc)

    token = create_password_reset_token()

    token.revoke(now)

    assert token.revoked_at == now

    assert token.is_valid_at(now) is False


# TEST 12: Repeated revocation preserves original timestamp
def test_revoke_already_revoked_token():

    first_revocation = datetime.now(timezone.utc)

    second_revocation = first_revocation + timedelta(minutes=5)

    token = create_password_reset_token()

    token.revoke(first_revocation)

    token.revoke(second_revocation)

    assert token.revoked_at == first_revocation


# TEST 13: Revoking an already used token does not change it
def test_revoke_already_used_token():

    original_used_at = datetime.now(timezone.utc)

    token = create_password_reset_token(
        used_at=original_used_at,
    )

    token.revoke(original_used_at + timedelta(minutes=5))

    assert token.used_at == original_used_at
    assert token.revoked_at is None
