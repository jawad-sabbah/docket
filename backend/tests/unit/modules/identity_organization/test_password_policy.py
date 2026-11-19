import pytest

from app.modules.identity_organization.domain.exceptions import (
    PasswordPolicyError,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)


def test_valid_password():

    policy = PasswordPolicy(compromised_passwords={"password123456789"})

    policy.validate("MyVeryStrongPassword123!")


def test_password_too_short():

    policy = PasswordPolicy(compromised_passwords=set())

    with pytest.raises(PasswordPolicyError):
        policy.validate("short")


def test_password_too_long():

    policy = PasswordPolicy(compromised_passwords=set())

    with pytest.raises(PasswordPolicyError):
        policy.validate("A" * 129)


def test_compromised_password():

    policy = PasswordPolicy(compromised_passwords={"password123456789"})

    with pytest.raises(PasswordPolicyError):
        policy.validate("PASSWORD123456789")
