import pytest

from uuid import uuid4
from datetime import datetime, timezone

from app.modules.identity_organization.application.use_cases.register_user import (
    RegisterUser,
)

from app.modules.identity_organization.application.dto.auth_dto import (
    RegisterUserInput,
)

from app.modules.identity_organization.domain.entities.user import User

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)

from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)

from app.modules.identity_organization.domain.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidEmailAddressError,
    InvalidFullNameError,
    PasswordPolicyError,
)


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


# Fake Unit of Work
class FakeUnitOfWork:

    def __init__(self, users):
        self.users = users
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


# Fake Password Hasher
class FakePasswordHasher:

    def __init__(self):
        self.hashed_passwords = []

    def hash_password(self, password):

        self.hashed_passwords.append(password)

        return f"hashed::{password}"

    def verify_password(self, password, password_hash):

        return password_hash == f"hashed::{password}"


# Test setup
def create_test_setup(existing_users=None, compromised_passwords=None):

    repository = FakeUserRepository(existing_users)

    uow = FakeUnitOfWork(repository)

    factory_calls = []

    def unit_of_work_factory():
        factory_calls.append(True)
        return uow

    hasher = FakePasswordHasher()

    password_policy = PasswordPolicy(
        compromised_passwords=compromised_passwords or set()
    )

    use_case = RegisterUser(
        unit_of_work_factory=unit_of_work_factory,
        password_hasher=hasher,
        password_policy=password_policy,
    )

    return use_case, repository, uow, hasher, factory_calls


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

    use_case, repository, uow, hasher, _ = create_test_setup()

    data = RegisterUserInput(
        full_name="  Jawad Sabbah  ",
        email=" JAWAD@Example.com ",
        password="MyVeryStrongPassword123!",
    )

    result = use_case.execute(data)

    assert result.full_name == "Jawad Sabbah"
    assert result.email == "jawad@example.com"
    assert result.is_active is True
    assert result.email_verified_at is None

    assert len(repository.saved_users) == 1

    saved_user = repository.saved_users[0]

    assert saved_user.password_hash.startswith("hashed::")
    assert saved_user.password_hash != data.password

    assert uow.committed is True
    assert uow.rolled_back is False

    assert len(hasher.hashed_passwords) == 1


# TEST 2: Duplicate email
def test_register_user_duplicate_email():

    existing_user = create_existing_user()

    use_case, repository, uow, hasher, _ = create_test_setup(
        existing_users={
            "sarah@example.com": existing_user
        }
    )

    data = RegisterUserInput(
        full_name="Sarah Haddad",
        email="SARAH@example.com",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(EmailAlreadyRegisteredError):

        use_case.execute(data)

    assert len(repository.saved_users) == 0

    assert len(hasher.hashed_passwords) == 0

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 3: Invalid email
def test_register_user_invalid_email():

    use_case, _, uow, _, factory_calls = create_test_setup()

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="invalid-email",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(InvalidEmailAddressError):

        use_case.execute(data)

    assert len(factory_calls) == 0


# TEST 4: Invalid password
def test_register_user_invalid_password():

    use_case, _, uow, _, factory_calls = create_test_setup()

    data = RegisterUserInput(
        full_name="Jawad Sabbah",
        email="jawad@example.com",
        password="short",
    )

    with pytest.raises(PasswordPolicyError):

        use_case.execute(data)

    assert len(factory_calls) == 0


# TEST 5: Invalid full name
def test_register_user_invalid_full_name():

    use_case, repository, uow, _, _ = create_test_setup()

    data = RegisterUserInput(
        full_name="     ",
        email="jawad@example.com",
        password="MyVeryStrongPassword123!",
    )

    with pytest.raises(InvalidFullNameError):

        use_case.execute(data)

    assert len(repository.saved_users) == 0

    assert uow.committed is False
    assert uow.rolled_back is True