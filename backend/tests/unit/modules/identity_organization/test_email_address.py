import pytest

from app.modules.identity_organization.domain.exceptions import (
    InvalidEmailAddressError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


def test_email_normalization():

    email = EmailAddress(" Sarah@Example.com ")

    assert email.value == "sarah@example.com"


def test_invalid_email():

    with pytest.raises(InvalidEmailAddressError):
        EmailAddress("invalid-email")


def test_email_without_domain():

    with pytest.raises(InvalidEmailAddressError):
        EmailAddress("sarah@")


def test_email_maximum_length():

    email = "a" * 250 + "@example.com"

    with pytest.raises(InvalidEmailAddressError):
        EmailAddress(email)


def test_email_is_immutable():

    email = EmailAddress("sarah@example.com")

    with pytest.raises(AttributeError):
        email.value = "other@example.com"
