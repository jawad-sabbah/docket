from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)


def test_generate_token():

    service = OpaqueTokenService()

    token = service.generate_token()

    assert isinstance(token, str)
    assert len(token) > 0


def test_generate_unique_tokens():

    service = OpaqueTokenService()

    token1 = service.generate_token()
    token2 = service.generate_token()

    assert token1 != token2


def test_hash_token():

    service = OpaqueTokenService()

    token = "my-secret-token"

    hashed_token = service.hash_token(token)

    assert isinstance(hashed_token, str)
    assert len(hashed_token) == 64
    assert hashed_token != token


def test_same_token_produces_same_hash():

    service = OpaqueTokenService()

    token = "my-secret-token"

    hash1 = service.hash_token(token)
    hash2 = service.hash_token(token)

    assert hash1 == hash2


def test_different_tokens_produce_different_hashes():

    service = OpaqueTokenService()

    hash1 = service.hash_token("token-one")
    hash2 = service.hash_token("token-two")

    assert hash1 != hash2
