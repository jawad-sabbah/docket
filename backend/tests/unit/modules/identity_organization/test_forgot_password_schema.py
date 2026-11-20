import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.forgot_password_schema import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
)


# TEST 1: Valid forgot password request
def test_forgot_password_request_valid():

    request = ForgotPasswordRequest(
        email="jawad@example.com",
    )

    assert request.email == "jawad@example.com"


# TEST 2: Missing email
def test_forgot_password_request_missing_email():

    with pytest.raises(ValidationError):
        ForgotPasswordRequest()


# TEST 3: Empty email
def test_forgot_password_request_empty_email():

    with pytest.raises(ValidationError):
        ForgotPasswordRequest(
            email="",
        )


# TEST 4: Maximum email length accepted
def test_forgot_password_request_max_length():

    email = "a" * 255

    request = ForgotPasswordRequest(
        email=email,
    )

    assert request.email == email


# TEST 5: Email exceeding maximum length
def test_forgot_password_request_exceeds_max_length():

    email = "a" * 256

    with pytest.raises(ValidationError):
        ForgotPasswordRequest(
            email=email,
        )


# TEST 6: Extra fields rejected
def test_forgot_password_request_extra_fields():

    with pytest.raises(ValidationError):
        ForgotPasswordRequest(
            email="jawad@example.com",
            user_id="123",
        )


# TEST 7: Valid forgot password response
def test_forgot_password_response_valid():

    message = (
        "If an account with this email exists, "
        "password reset instructions will be sent."
    )

    response = ForgotPasswordResponse(
        message=message,
    )

    assert response.message == message


# TEST 8: Response requires message
def test_forgot_password_response_missing_message():

    with pytest.raises(ValidationError):
        ForgotPasswordResponse()
