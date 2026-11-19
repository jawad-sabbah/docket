from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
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
