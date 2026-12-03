import re

import pytest

from app.modules.identity_organization.application.services.invitation_token_manager import (
    GeneratedInvitationToken,
    InvitationTokenManager,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)

# ============================================================
# TEST HELPER
# ============================================================


@pytest.fixture
def token_manager():

    return InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )


# ============================================================
# TEST 1: GENERATE INVITATION TOKEN
# ============================================================


def test_generate_invitation_token(token_manager):

    result = token_manager.generate()

    assert isinstance(result, GeneratedInvitationToken)

    assert isinstance(result.raw_token, str)

    assert len(result.raw_token) > 0

    assert isinstance(result.token_hash, str)

    assert len(result.token_hash) == 64


# ============================================================
# TEST 2: RAW TOKEN AND HASH ARE DIFFERENT
# ============================================================


def test_raw_token_is_not_stored_as_hash(token_manager):

    result = token_manager.generate()

    assert result.raw_token != result.token_hash


# ============================================================
# TEST 3: HASH HAS SHA-256 HEX FORMAT
# ============================================================


def test_token_hash_has_sha256_format(token_manager):

    result = token_manager.generate()

    assert re.fullmatch(
        r"[0-9a-f]{64}",
        result.token_hash,
    )


# ============================================================
# TEST 4: GENERATED TOKEN CAN BE VERIFIED
# ============================================================


def test_verify_generated_token(token_manager):

    result = token_manager.generate()

    is_valid = token_manager.verify(
        raw_token=result.raw_token,
        stored_token_hash=result.token_hash,
    )

    assert is_valid is True


# ============================================================
# TEST 5: DIFFERENT TOKEN IS REJECTED
# ============================================================


def test_verify_wrong_token(token_manager):

    result = token_manager.generate()

    is_valid = token_manager.verify(
        raw_token="another-invalid-token",
        stored_token_hash=result.token_hash,
    )

    assert is_valid is False


# ============================================================
# TEST 6: EMPTY RAW TOKEN IS REJECTED
# ============================================================


def test_verify_empty_raw_token(token_manager):

    result = token_manager.generate()

    assert (
        token_manager.verify(
            raw_token="",
            stored_token_hash=result.token_hash,
        )
        is False
    )


# ============================================================
# TEST 7: EMPTY STORED HASH IS REJECTED
# ============================================================


def test_verify_empty_stored_hash(token_manager):

    result = token_manager.generate()

    assert (
        token_manager.verify(
            raw_token=result.raw_token,
            stored_token_hash="",
        )
        is False
    )


# ============================================================
# TEST 8: GENERATED TOKENS ARE UNIQUE
# ============================================================


def test_generated_invitation_tokens_are_unique(token_manager):

    first = token_manager.generate()

    second = token_manager.generate()

    assert first.raw_token != second.raw_token

    assert first.token_hash != second.token_hash


# ============================================================
# TEST 9: RAW TOKEN IS HIDDEN FROM OBJECT REPRESENTATION
# ============================================================


def test_raw_token_is_not_exposed_in_representation(token_manager):

    result = token_manager.generate()

    representation = repr(result)

    assert result.raw_token not in representation

    assert result.token_hash in representation


# ============================================================
# TEST 10: GENERATED TOKEN OBJECT IS IMMUTABLE
# ============================================================


def test_generated_invitation_token_is_immutable(token_manager):

    result = token_manager.generate()

    with pytest.raises(AttributeError):
        result.raw_token = "modified-token"


# ============================================================
# TEST 11: HASH SUBMITTED TOKEN
# ============================================================


def test_hash_token_matches_generated_token(token_manager):

    generated = token_manager.generate()

    result = token_manager.hash_token(generated.raw_token)

    assert result == generated.token_hash


# ============================================================
# TEST 12: REJECT EMPTY TOKEN DURING HASHING
# ============================================================


def test_hash_token_rejects_empty_token(token_manager):

    with pytest.raises(InvalidInvitationTokenError):
        token_manager.hash_token("")
