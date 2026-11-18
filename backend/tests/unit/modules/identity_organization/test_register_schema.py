from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.register_schema import (
    RegisterUserRequest,
    RegisterUserResponse,
)


def test_valid_registration_request():

    request = RegisterUserRequest(
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        password="MyVeryStrongPassword123!",
    )

    assert request.full_name == "Jawad Sabbah"
    assert request.email == "jawad@example.com"
    assert request.password == "MyVeryStrongPassword123!"


def test_missing_full_name():

    with pytest.raises(ValidationError):
        RegisterUserRequest(
            email="jawad@example.com",
            password="MyVeryStrongPassword123!",
        )


def test_password_too_short():

    with pytest.raises(ValidationError):
        RegisterUserRequest(
            full_name="Jawad Sabbah",
            email="jawad@example.com",
            password="short",
        )


def test_full_name_too_long():

    with pytest.raises(ValidationError):
        RegisterUserRequest(
            full_name="A" * 151,
            email="jawad@example.com",
            password="MyVeryStrongPassword123!",
        )


def test_unexpected_field_rejected():

    with pytest.raises(ValidationError):
        RegisterUserRequest(
            full_name="Jawad Sabbah",
            email="jawad@example.com",
            password="MyVeryStrongPassword123!",
            role="owner",
        )


def test_registration_response():

    user_id = uuid4()

    response = RegisterUserResponse(
        id=user_id,
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        is_active=True,
        email_verified_at=None,
        verification_email_sent=True,
    )

    assert response.id == user_id
    assert response.is_active is True
    assert response.email_verified_at is None
    assert response.verification_email_sent is True

    assert "password_hash" not in response.model_dump()
