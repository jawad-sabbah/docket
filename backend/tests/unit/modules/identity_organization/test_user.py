from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.entities.user import User
from app.modules.identity_organization.domain.exceptions import InvalidFullNameError
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


def create_user(full_name):

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name=full_name,
        email=EmailAddress("jawad@example.com"),
        password_hash="argon2id-hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def test_create_valid_user():

    user = create_user("Jawad Sabbah")

    assert user.full_name == "Jawad Sabbah"
    assert user.is_active is True
    assert user.email_verified_at is None


def test_full_name_is_trimmed():

    user = create_user("   Jawad Sabbah   ")

    assert user.full_name == "Jawad Sabbah"


def test_empty_full_name():

    with pytest.raises(InvalidFullNameError):
        create_user("")


def test_full_name_with_only_spaces():

    with pytest.raises(InvalidFullNameError):
        create_user("     ")


def test_full_name_exceeds_150_characters():

    with pytest.raises(InvalidFullNameError):
        create_user("A" * 151)


def test_unicode_full_name():

    user = create_user("جواد صباح")

    assert user.full_name == "جواد صباح"
