import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.reset_password_schema import (
    ResetPasswordRequest,
    ResetPasswordResponse,
)


# TEST 1: Valid reset password request
def test_reset_password_request_valid():

    request = ResetPasswordRequest(
        token="valid-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    assert request.token == "valid-reset-token"

    assert request.new_password == "MyNewStrongPassword123!"


# TEST 2: Missing token
def test_reset_password_request_missing_token():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            new_password="MyNewStrongPassword123!",
        )


# TEST 3: Empty token
def test_reset_password_request_empty_token():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            token="",
            new_password="MyNewStrongPassword123!",
        )


# TEST 4: Missing new password
def test_reset_password_request_missing_password():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            token="valid-reset-token",
        )


# TEST 5: Password below minimum length
def test_reset_password_request_short_password():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            token="valid-reset-token",
            new_password="Short123!",
        )


# TEST 6: Password exceeding maximum length
def test_reset_password_request_long_password():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            token="valid-reset-token",
            new_password="A" * 129,
        )


# TEST 7: Maximum password length accepted
def test_reset_password_request_max_password_length():

    password = "A" * 128

    request = ResetPasswordRequest(
        token="valid-reset-token",
        new_password=password,
    )

    assert request.new_password == password


# TEST 8: Extra fields rejected
def test_reset_password_request_extra_fields():

    with pytest.raises(ValidationError):
        ResetPasswordRequest(
            token="valid-reset-token",
            new_password="MyNewStrongPassword123!",
            user_id="123",
        )


# TEST 9: Sensitive values hidden from representation
def test_reset_password_request_sensitive_values_hidden():

    request = ResetPasswordRequest(
        token="secret-reset-token",
        new_password="SecretPassword123!",
    )

    assert "secret-reset-token" not in repr(request)

    assert "SecretPassword123!" not in repr(request)


# TEST 10: Valid response
def test_reset_password_response_valid():

    message = "Your password has been reset successfully. You can now sign in."

    response = ResetPasswordResponse(
        message=message,
    )

    assert response.message == message


# TEST 11: Response requires message
def test_reset_password_response_missing_message():

    with pytest.raises(ValidationError):
        ResetPasswordResponse()
