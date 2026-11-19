from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.verify_email_schema import (
    VerifyEmailRequest,
    VerifyEmailResponse,
)


def test_valid_verification_request():

    request = VerifyEmailRequest(
        token="raw-verification-token",
    )

    assert request.token == "raw-verification-token"

    assert "raw-verification-token" not in repr(request)


def test_empty_token_rejected():

    with pytest.raises(ValidationError):
        VerifyEmailRequest(token="")


def test_missing_token_rejected():

    with pytest.raises(ValidationError):
        VerifyEmailRequest()


def test_extra_fields_rejected():

    with pytest.raises(ValidationError):
        VerifyEmailRequest(
            token="raw-token",
            user_id=str(uuid4()),
        )


def test_valid_verification_response():

    user_id = uuid4()
    now = datetime.now(timezone.utc)

    response = VerifyEmailResponse(
        user_id=user_id,
        email="sarah@example.com",
        email_verified_at=now,
    )

    assert response.user_id == user_id
    assert response.email == "sarah@example.com"
    assert response.email_verified_at == now
