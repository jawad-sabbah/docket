from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    LoginUserInput,
    LoginUserOutput,
    RegisterUserInput,
    RegisterUserOutput,
)


def test_register_user_input():

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        password="MyStrongPassword123!",
    )

    assert data.full_name == "Jawad Sabbah"
    assert data.email == "jawad@example.com"
    assert data.password == "MyStrongPassword123!"

    assert "MyStrongPassword123!" not in repr(data)


def test_register_user_output():

    user_id = uuid4()

    result = RegisterUserOutput(
        id=user_id,
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        is_active=True,
        email_verified_at=None,
        verification_email_sent=True,
    )

    assert result.id == user_id
    assert result.full_name == "Jawad Sabbah"
    assert result.email == "jawad@example.com"
    assert result.is_active is True
    assert result.email_verified_at is None
    assert result.verification_email_sent is True


# TEST 1: Valid LoginInput
def test_login_input_valid():

    data = LoginUserInput(
        email="jawad@example.com",
        password="MyPassword123!",
    )

    assert data.email == "jawad@example.com"
    assert data.password == "MyPassword123!"


# TEST 2: Password is hidden from representation
def test_login_input_password_not_in_repr():

    data = LoginUserInput(
        email="jawad@example.com",
        password="MyPassword123!",
    )

    assert "MyPassword123!" not in repr(data)


# TEST 3: LoginInput is immutable
def test_login_input_is_immutable():

    data = LoginUserInput(
        email="jawad@example.com",
        password="MyPassword123!",
    )

    with pytest.raises(FrozenInstanceError):
        data.email = "other@example.com"


# TEST 4: Valid LoginOutput
def test_login_output_valid():

    user_id = uuid4()

    result = LoginUserOutput(
        access_token="access-jwt-token",
        refresh_token="refresh-opaque-token",
        expires_in=900,
        user_id=user_id,
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    assert result.access_token == "access-jwt-token"
    assert result.refresh_token == "refresh-opaque-token"
    assert result.expires_in == 900
    assert result.user_id == user_id
    assert result.full_name == "Jawad Sabbah"
    assert result.email == "jawad@example.com"


# TEST 5: Tokens are hidden from representation
def test_login_output_tokens_not_in_repr():

    result = LoginUserOutput(
        access_token="secret-access-token",
        refresh_token="secret-refresh-token",
        expires_in=900,
        user_id=uuid4(),
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    assert "secret-access-token" not in repr(result)
    assert "secret-refresh-token" not in repr(result)


# TEST 6: LoginOutput is immutable
def test_login_output_is_immutable():

    result = LoginUserOutput(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_in=900,
        user_id=uuid4(),
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    with pytest.raises(FrozenInstanceError):
        result.access_token = "another-token"
