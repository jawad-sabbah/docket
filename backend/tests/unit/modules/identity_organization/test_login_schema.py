from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.login_schema import (
    LoginUserInfo,
    LoginUserRequest,
    LoginUserResponse,
)


# TEST 1: Valid login request
def test_login_user_request_valid():

    request = LoginUserRequest(
        email="jawad@example.com",
        password="MyPassword123!",
    )

    assert request.email == "jawad@example.com"
    assert request.password == "MyPassword123!"


# TEST 2: Password is excluded from model representation
def test_login_password_not_in_repr():

    request = LoginUserRequest(
        email="jawad@example.com",
        password="MyPassword123!",
    )

    assert "MyPassword123!" not in repr(request)


# TEST 3: Missing email
def test_login_request_missing_email():

    with pytest.raises(ValidationError):
        LoginUserRequest(
            password="MyPassword123!",
        )


# TEST 4: Missing password
def test_login_request_missing_password():

    with pytest.raises(ValidationError):
        LoginUserRequest(
            email="jawad@example.com",
        )


# TEST 5: Empty email
def test_login_request_empty_email():

    with pytest.raises(ValidationError):
        LoginUserRequest(
            email="",
            password="MyPassword123!",
        )


# TEST 6: Empty password
def test_login_request_empty_password():

    with pytest.raises(ValidationError):
        LoginUserRequest(
            email="jawad@example.com",
            password="",
        )


# TEST 7: Extra fields rejected
def test_login_request_extra_fields():

    with pytest.raises(ValidationError):
        LoginUserRequest(
            email="jawad@example.com",
            password="MyPassword123!",
            user_id=str(uuid4()),
        )


# TEST 8: Valid login response
def test_login_user_response_valid():

    user_id = uuid4()

    user = LoginUserInfo(
        id=user_id,
        full_name="Jawad Sabbah",
        email="jawad@example.com",
    )

    response = LoginUserResponse(
        access_token="generated-jwt-token",
        expires_in=900,
        user=user,
    )

    assert response.access_token == "generated-jwt-token"
    assert response.token_type == "Bearer"
    assert response.expires_in == 900

    assert response.user.id == user_id
    assert response.user.full_name == "Jawad Sabbah"
    assert response.user.email == "jawad@example.com"


# TEST 9: Access token excluded from representation
def test_login_response_token_not_in_repr():

    response = LoginUserResponse(
        access_token="secret-jwt-token",
        expires_in=900,
        user=LoginUserInfo(
            id=uuid4(),
            full_name="Jawad Sabbah",
            email="jawad@example.com",
        ),
    )

    assert "secret-jwt-token" not in repr(response)


# TEST 10: Invalid expiration
def test_login_response_invalid_expiration():

    with pytest.raises(ValidationError):
        LoginUserResponse(
            access_token="jwt-token",
            expires_in=0,
            user=LoginUserInfo(
                id=uuid4(),
                full_name="Jawad Sabbah",
                email="jawad@example.com",
            ),
        )


# TEST 11: Invalid token type
def test_login_response_invalid_token_type():

    with pytest.raises(ValidationError):
        LoginUserResponse(
            access_token="jwt-token",
            token_type="Basic",
            expires_in=900,
            user=LoginUserInfo(
                id=uuid4(),
                full_name="Jawad Sabbah",
                email="jawad@example.com",
            ),
        )


# TEST 12: Invalid user UUID
def test_login_response_invalid_user_id():

    with pytest.raises(ValidationError):
        LoginUserInfo(
            id="not-a-valid-uuid",
            full_name="Jawad Sabbah",
            email="jawad@example.com",
        )
