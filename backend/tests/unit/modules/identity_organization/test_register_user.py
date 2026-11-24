from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    RegisterUserInput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)
from app.modules.identity_organization.domain.entities.user import User
from app.modules.identity_organization.domain.exceptions import (
    EmailAlreadyRegisteredError,
    EmailVerificationRequiredError,
    InvalidEmailAddressError,
    InvalidFullNameError,
    PasswordPolicyError,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


# Fake Email Sender
class FakeEmailSender:
    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.calls = []
        self.was_committed = None
        self.uow = None

    def send_verification_email(
        self,
        recipient,
        verification_url,
    ):

        self.calls.append(
            {
                "recipient": recipient.value,
                "verification_url": verification_url,
            }
        )

        self.was_committed = self.uow.committed

        if self.should_fail:
            raise EmailDeliveryError("Email delivery failed.")


# Fake User Repository
class FakeUserRepository:
    def __init__(self, existing_users=None):
        self.users = existing_users or {}
        self.saved_users = []

    def get_by_email(self, email):
        return self.users.get(email.value)

    def save(self, user):
        self.users[user.email.value] = user
        self.saved_users.append(user)


# Fake Email Verification Token Repository
class FakeEmailVerificationTokenRepository:
    def __init__(self):
        self.tokens = []

    def add(self, token):
        self.tokens.append(token)


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(self, users):
        self.users = users
        self.email_verification_tokens = FakeEmailVerificationTokenRepository()
        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if exc_type is not None and not self.committed:
            self.rollback()

        return False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


# Fake Token Service
class FakeTokenService:
    def generate_token(self):
        return "raw-verification-token"

    def hash_token(self, token):
        return f"hashed::{token}"


# Fake Password Hasher
class FakePasswordHasher:
    def __init__(self):
        self.hashed_passwords = []

    def hash_password(self, password):
        self.hashed_passwords.append(password)
        return f"hashed::{password}"

    def verify_password(self, password, password_hash):
        return password_hash == f"hashed::{password}"


# Test Setup
def create_test_setup(
    existing_users=None,
    compromised_passwords=None,
):

    repository = FakeUserRepository(existing_users)

    uow = FakeUnitOfWork(repository)

    email_sender = FakeEmailSender()
    email_sender.uow = uow

    factory_calls = []

    def unit_of_work_factory():
        factory_calls.append(True)
        return uow

    hasher = FakePasswordHasher()

    password_policy = PasswordPolicy(
        compromised_passwords=compromised_passwords or set()
    )

    token_service = FakeTokenService()

    use_case = RegisterUser(
        unit_of_work_factory=unit_of_work_factory,
        password_hasher=hasher,
        password_policy=password_policy,
        token_service=token_service,
        email_sender=email_sender,
        email_verification_url=("http://localhost:3000/verify-email"),
    )

    return (
        use_case,
        repository,
        uow,
        hasher,
        factory_calls,
        email_sender,
    )


def create_existing_user():

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="existing-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


# TEST 1: Successful registration
def test_register_user_success():

    (
        use_case,
        repository,
        uow,
        hasher,
        _,
        email_sender,
    ) = create_test_setup()

    data = RegisterUserInput(
        full_name="  Jawad Sabbah  ",
        email=" JAWAD@Example.com ",
        password="MyVeryStrongPassword123!",
    )

    result = use_case.execute(data)

    # User assertions
    assert result.full_name == "Jawad Sabbah"
    assert result.email == "jawad@example.com"
    assert result.is_active is True
    assert result.email_verified_at is None

    assert len(repository.saved_users) == 1

    saved_user = repository.saved_users[0]

    assert saved_user.password_hash.startswith("hashed::")
    assert saved_user.password_hash != data.password

    # Transaction assertions
    assert uow.committed is True
    assert uow.rolled_back is False

    # Password hashing assertion
    assert len(hasher.hashed_passwords) == 1

    # Verification token assertions
    assert len(uow.email_verification_tokens.tokens) == 1

    saved_token = uow.email_verification_tokens.tokens[0]

    assert saved_token.user_id == saved_user.id
    assert saved_token.email.value == "jawad@example.com"

    assert saved_token.token_hash == ("hashed::raw-verification-token")

    assert saved_token.used_at is None
    assert saved_token.revoked_at is None

    assert saved_token.expires_at == (saved_token.created_at + timedelta(hours=24))

    # Email delivery assertions
    assert result.verification_email_sent is True

    assert len(email_sender.calls) == 1

    assert email_sender.calls[0]["recipient"] == ("jawad@example.com")

    assert "token=raw-verification-token" in (email_sender.calls[0]["verification_url"])

    # Email must be sent after database commit
    assert email_sender.was_committed is True


# TEST 2: Duplicate email - existing verified account
def test_register_user_duplicate_email():

    existing_user = create_existing_user()

    # Make sure the existing account is verified.
    existing_user.email_verified_at = datetime.now(timezone.utc)

    (
        use_case,
        repository,
        uow,
        hasher,
        _,
        email_sender,
    ) = create_test_setup(existing_users={"sarah@example.com": existing_user})

    data = RegisterUserInput(
        full_name="Sarah Haddad",
        email="SARAH@example.com",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        use_case.execute(data)

    assert len(repository.saved_users) == 0
    assert len(hasher.hashed_passwords) == 0

    assert len(uow.email_verification_tokens.tokens) == 0

    assert uow.committed is False
    assert uow.rolled_back is True

    assert len(email_sender.calls) == 0


# TEST 3: Duplicate email - existing unverified account
def test_register_user_existing_unverified_email():

    existing_user = create_existing_user()

    # Ensure email is not verified.
    existing_user.email_verified_at = None

    (
        use_case,
        repository,
        uow,
        hasher,
        _,
        email_sender,
    ) = create_test_setup(existing_users={"sarah@example.com": existing_user})

    data = RegisterUserInput(
        full_name="Sarah Haddad",
        email="sarah@example.com",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(EmailVerificationRequiredError):
        use_case.execute(data)

    assert len(repository.saved_users) == 0
    assert len(hasher.hashed_passwords) == 0

    assert len(uow.email_verification_tokens.tokens) == 0

    assert uow.committed is False
    assert uow.rolled_back is True

    assert len(email_sender.calls) == 0


# TEST 4: Invalid email
def test_register_user_invalid_email():

    (
        use_case,
        _,
        uow,
        _,
        factory_calls,
        email_sender,
    ) = create_test_setup()

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="invalid-email",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(InvalidEmailAddressError):
        use_case.execute(data)

    assert len(factory_calls) == 0
    assert len(email_sender.calls) == 0


# TEST 5: Invalid password
def test_register_user_invalid_password():

    (
        use_case,
        _,
        uow,
        _,
        factory_calls,
        email_sender,
    ) = create_test_setup()

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        password="short",
    )

    with pytest.raises(PasswordPolicyError):
        use_case.execute(data)

    assert len(factory_calls) == 0
    assert len(email_sender.calls) == 0


# TEST 6: Invalid full name
def test_register_user_invalid_full_name():

    (
        use_case,
        repository,
        uow,
        _,
        _,
        email_sender,
    ) = create_test_setup()

    data = RegisterUserInput(
        full_name="     ",
        email="jawad@example.com",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(InvalidFullNameError):
        use_case.execute(data)

    assert len(repository.saved_users) == 0

    assert len(uow.email_verification_tokens.tokens) == 0

    assert uow.committed is False
    assert uow.rolled_back is True

    assert len(email_sender.calls) == 0


# TEST 7: Registration succeeds when email delivery fails
def test_registration_succeeds_when_email_delivery_fails():

    (
        use_case,
        repository,
        uow,
        hasher,
        _,
        email_sender,
    ) = create_test_setup()

    email_sender.should_fail = True

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        password="MyVeryStrongPassword123!",
    )

    result = use_case.execute(data)

    # Registration must still succeed
    assert result.verification_email_sent is False

    assert len(repository.saved_users) == 1

    assert len(uow.email_verification_tokens.tokens) == 1

    # Database transaction must remain committed
    assert uow.committed is True
    assert uow.rolled_back is False

    # Password must have been hashed
    assert len(hasher.hashed_passwords) == 1

    # Email sending was attempted after commit
    assert len(email_sender.calls) == 1
    assert email_sender.was_committed is True
