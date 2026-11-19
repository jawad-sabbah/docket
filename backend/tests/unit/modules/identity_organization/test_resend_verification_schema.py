import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.resend_verification_schema import (
    ResendVerificationRequest,
    ResendVerificationResponse,
)


def test_valid_request():

    request = ResendVerificationRequest(
        email="sarah@example.com",
    )

    assert request.email == "sarah@example.com"


def test_email_whitespace_is_stripped():

    request = ResendVerificationRequest(
        email="  sarah@example.com  ",
    )

    assert request.email == "sarah@example.com"


def test_empty_email_rejected():

    with pytest.raises(ValidationError):
        ResendVerificationRequest(email="")


def test_whitespace_only_email_rejected():

    with pytest.raises(ValidationError):
        ResendVerificationRequest(email="   ")


def test_email_too_long():

    with pytest.raises(ValidationError):
        ResendVerificationRequest(
            email="a" * 250 + "@example.com",
        )


def test_extra_fields_rejected():

    with pytest.raises(ValidationError):
        ResendVerificationRequest(
            email="sarah@example.com",
            user_id="123",
        )


def test_valid_response():

    response = ResendVerificationResponse(
        message="If an eligible account exists, a verification email will be sent."
    )

    assert response.message
