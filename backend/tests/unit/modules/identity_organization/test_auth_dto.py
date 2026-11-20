from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserInput,
    AuthenticateUserOutput,
    ForgotPasswordInput,
    ForgotPasswordOutput,
    LoginUserInput,
    LoginUserOutput,
    LogoutUserInput,
    RefreshAccessTokenInput,
    RefreshAccessTokenOutput,
    RegisterUserInput,
    RegisterUserOutput,
    ResetPasswordInput,
    ResetPasswordOutput,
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


# TEST 7: Valid RefreshAccessTokenInput
def test_refresh_access_token_input():

    data = RefreshAccessTokenInput(
        refresh_token="raw-refresh-token",
    )

    assert data.refresh_token == "raw-refresh-token"


# TEST 8: Refresh token hidden from representation
def test_refresh_access_token_input_token_not_in_repr():

    data = RefreshAccessTokenInput(
        refresh_token="secret-refresh-token",
    )

    assert "secret-refresh-token" not in repr(data)


# TEST 9: RefreshAccessTokenInput is immutable
def test_refresh_access_token_input_is_immutable():

    data = RefreshAccessTokenInput(
        refresh_token="raw-refresh-token",
    )

    with pytest.raises(FrozenInstanceError):
        data.refresh_token = "another-token"


# TEST 10: Valid RefreshAccessTokenOutput
def test_refresh_access_token_output():

    result = RefreshAccessTokenOutput(
        access_token="new-access-jwt",
        refresh_token="new-refresh-token",
        expires_in=900,
        refresh_token_expires_in=1728000,
    )

    assert result.access_token == "new-access-jwt"
    assert result.refresh_token == "new-refresh-token"
    assert result.expires_in == 900
    assert result.refresh_token_expires_in == 1728000


# TEST 11: Both tokens hidden from representation
def test_refresh_access_token_output_tokens_not_in_repr():

    result = RefreshAccessTokenOutput(
        access_token="secret-access-token",
        refresh_token="secret-refresh-token",
        expires_in=900,
        refresh_token_expires_in=1728000,
    )

    assert "secret-access-token" not in repr(result)
    assert "secret-refresh-token" not in repr(result)


# TEST 12: RefreshAccessTokenOutput is immutable
def test_refresh_access_token_output_is_immutable():

    result = RefreshAccessTokenOutput(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_in=900,
        refresh_token_expires_in=1728000,
    )

    with pytest.raises(FrozenInstanceError):
        result.refresh_token = "another-token"


# TEST: Valid LogoutUserInput
def test_logout_user_input():

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    assert data.refresh_token == "raw-refresh-token"


# TEST: Refresh token hidden from representation
def test_logout_user_input_token_not_in_repr():

    data = LogoutUserInput(
        refresh_token="secret-refresh-token",
    )

    assert "secret-refresh-token" not in repr(data)


# TEST: LogoutUserInput is immutable
def test_logout_user_input_is_immutable():

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    with pytest.raises(FrozenInstanceError):
        data.refresh_token = "another-token"


# TEST 1: Valid AuthenticateUserInput
def test_authenticate_user_input():

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    assert data.access_token == "valid-access-jwt"


# TEST 2: Access token hidden from representation
def test_authenticate_user_input_token_not_in_repr():

    data = AuthenticateUserInput(
        access_token="secret-access-token",
    )

    assert "secret-access-token" not in repr(data)


# TEST 3: AuthenticateUserInput is immutable
def test_authenticate_user_input_is_immutable():

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(FrozenInstanceError):
        data.access_token = "another-token"


# TEST 4: Valid AuthenticateUserOutput
def test_authenticate_user_output():

    user_id = uuid4()
    session_id = uuid4()

    result = AuthenticateUserOutput(
        user_id=user_id,
        session_id=session_id,
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    assert result.user_id == user_id
    assert result.session_id == session_id
    assert result.full_name == "Jawad Sabbah"
    assert result.email == "jawad@example.com"


# TEST 5: AuthenticateUserOutput is immutable
def test_authenticate_user_output_is_immutable():

    result = AuthenticateUserOutput(
        user_id=uuid4(),
        session_id=uuid4(),
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    with pytest.raises(FrozenInstanceError):
        result.user_id = uuid4()


# TEST 6: Output does not expose authentication tokens
def test_authenticate_user_output_contains_no_tokens():

    result = AuthenticateUserOutput(
        user_id=uuid4(),
        session_id=uuid4(),
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    assert not hasattr(result, "access_token")
    assert not hasattr(result, "refresh_token")


# TEST 1: Valid ForgotPasswordInput
def test_forgot_password_input():

    data = ForgotPasswordInput(
        email="jawad@example.com",
    )

    assert data.email == "jawad@example.com"


# TEST 2: ForgotPasswordInput is immutable
def test_forgot_password_input_is_immutable():

    data = ForgotPasswordInput(
        email="jawad@example.com",
    )

    with pytest.raises(FrozenInstanceError):
        data.email = "other@example.com"


# TEST 3: Valid ForgotPasswordOutput
def test_forgot_password_output():

    message = (
        "If an account with this email exists, "
        "password reset instructions will be sent."
    )

    result = ForgotPasswordOutput(
        message=message,
    )

    assert result.message == message


# TEST 4: ForgotPasswordOutput is immutable
def test_forgot_password_output_is_immutable():

    result = ForgotPasswordOutput(
        message="Password reset instructions will be sent.",
    )

    with pytest.raises(FrozenInstanceError):
        result.message = "Another message."


# TEST 1: Valid ResetPasswordInput
def test_reset_password_input():

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    assert data.token == "raw-reset-token"
    assert data.new_password == "MyNewStrongPassword123!"


# TEST 2: Sensitive values hidden from representation
def test_reset_password_input_secrets_not_in_repr():

    data = ResetPasswordInput(
        token="secret-reset-token",
        new_password="SecretPassword123!",
    )

    assert "secret-reset-token" not in repr(data)
    assert "SecretPassword123!" not in repr(data)


# TEST 3: ResetPasswordInput is immutable
def test_reset_password_input_is_immutable():

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(FrozenInstanceError):
        data.token = "another-token"


# TEST 4: Valid ResetPasswordOutput
def test_reset_password_output():

    message = "Your password has been reset successfully. You can now sign in."

    result = ResetPasswordOutput(
        message=message,
    )

    assert result.message == message


# TEST 5: ResetPasswordOutput is immutable
def test_reset_password_output_is_immutable():

    result = ResetPasswordOutput(
        message="Password reset successful.",
    )

    with pytest.raises(FrozenInstanceError):
        result.message = "Another message."
