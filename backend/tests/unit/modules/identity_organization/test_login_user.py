from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    LoginUserInput,
)
from app.modules.identity_organization.application.use_cases.login_user import (
    LoginUser,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
    InvalidCredentialsError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


# Fake User Repository
class FakeUserRepository:
    def __init__(self, user=None):

        self.user = user
        self.looked_up_emails = []

    def get_by_email(self, email):

        self.looked_up_emails.append(email.value)

        if self.user is None:
            return None

        if self.user.email.value == email.value:
            return self.user

        return None


# Fake Auth Session Repository
class FakeAuthSessionRepository:
    def __init__(self):

        self.sessions = []
        self.saved_sessions = []

    def save(self, session):

        self.sessions.append(session)
        self.saved_sessions.append(session)


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(self, user):

        self.users = FakeUserRepository(user)

        # Keep the same singular name as our SQLAlchemyUnitOfWork
        self.auth_session = FakeAuthSessionRepository()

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
    def __init__(self, password_valid=True):

        self.password_valid = password_valid
        self.calls = []

    def verify_password(self, password, password_hash):

        self.calls.append(
            {
                "password": password,
                "password_hash": password_hash,
            }
        )

        return self.password_valid


# Fake Token Service
class FakeTokenService:
    def __init__(self):

        self.generated_tokens = []
        self.hashed_tokens = []

    def generate_token(self):

        token = "raw-refresh-token"

        self.generated_tokens.append(token)

        return token

    def hash_token(self, token):

        hashed_token = f"hashed::{token}"

        self.hashed_tokens.append(token)

        return hashed_token


# Fake Access Token Service
class FakeAccessTokenService:
    def __init__(self, should_fail=False):

        self.should_fail = should_fail
        self.calls = []

    def generate(self, user_id, session_id):

        self.calls.append(
            {
                "user_id": user_id,
                "session_id": session_id,
            }
        )

        if self.should_fail:
            raise RuntimeError("JWT generation failed.")

        return "generated-access-jwt"


# Helper: Create User
def create_user(
    is_active=True,
    email_verified_at=None,
):

    now = datetime.now(timezone.utc)

    if email_verified_at is None and is_active:
        email_verified_at = now

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="argon2-hashed-password",
        is_active=is_active,
        created_at=now,
        updated_at=now,
        email_verified_at=email_verified_at,
    )


# Test Setup
def create_test_setup(
    user_exists=True,
    user=None,
    password_valid=True,
    jwt_should_fail=False,
):

    if user_exists and user is None:
        user = create_user()

    uow = FakeUnitOfWork(user)

    password_hasher = FakePasswordHasher(
        password_valid=password_valid,
    )

    token_service = FakeTokenService()

    access_token_service = FakeAccessTokenService(
        should_fail=jwt_should_fail,
    )

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = LoginUser(
        unit_of_work_factory=unit_of_work_factory,
        password_hasher=password_hasher,
        access_token_service=access_token_service,
        token_service=token_service,
        access_token_expires_in_seconds=900,
    )

    return (
        use_case,
        user,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        factory_calls,
    )


# TEST 1: Successful login
def test_login_user_success():

    (
        use_case,
        user,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup()

    data = LoginUserInput(
        email=" SARAH@Example.com ",
        password="MyPassword123!",
    )

    result = use_case.execute(data)

    assert result.access_token == "generated-access-jwt"

    assert result.refresh_token == "raw-refresh-token"

    assert result.expires_in == 900

    assert result.user_id == user.id

    assert result.full_name == "Sarah Haddad"

    assert result.email == "sarah@example.com"

    assert uow.committed is True
    assert uow.rolled_back is False

    assert len(password_hasher.calls) == 1

    assert len(token_service.generated_tokens) == 1

    assert len(access_token_service.calls) == 1


# TEST 2: User does not exist
def test_login_user_not_found():

    (
        use_case,
        _,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user_exists=False,
    )

    data = LoginUserInput(
        email="unknown@example.com",
        password="MyPassword123!",
    )

    with pytest.raises(InvalidCredentialsError):
        use_case.execute(data)

    assert len(password_hasher.calls) == 0

    assert len(token_service.generated_tokens) == 0

    assert len(access_token_service.calls) == 0

    assert len(uow.auth_session.saved_sessions) == 0

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 3: Incorrect password
def test_login_user_invalid_password():

    (
        use_case,
        _,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        password_valid=False,
    )

    data = LoginUserInput(
        email="sarah@example.com",
        password="WrongPassword123!",
    )

    with pytest.raises(InvalidCredentialsError):
        use_case.execute(data)

    assert len(password_hasher.calls) == 1

    assert len(token_service.generated_tokens) == 0

    assert len(access_token_service.calls) == 0

    assert len(uow.auth_session.saved_sessions) == 0

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 4: Inactive user
def test_login_user_inactive():

    user = create_user(is_active=False)

    (
        use_case,
        _,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(user=user)

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    with pytest.raises(InactiveUserError):
        use_case.execute(data)

    assert len(password_hasher.calls) == 1

    assert len(token_service.generated_tokens) == 0

    assert len(access_token_service.calls) == 0

    assert len(uow.auth_session.saved_sessions) == 0

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 5: Email not verified
def test_login_user_email_not_verified():

    user = create_user()

    user.email_verified_at = None

    # Explicitly ensure this user is active but unverified
    user.is_active = True

    (
        use_case,
        _,
        uow,
        password_hasher,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(user=user)

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    with pytest.raises(EmailNotVerifiedError):
        use_case.execute(data)

    assert len(password_hasher.calls) == 1

    assert len(token_service.generated_tokens) == 0

    assert len(access_token_service.calls) == 0

    assert len(uow.auth_session.saved_sessions) == 0

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 6: Authentication session is created correctly
def test_login_creates_auth_session():

    (
        use_case,
        user,
        uow,
        _,
        _,
        _,
        _,
    ) = create_test_setup()

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    use_case.execute(data)

    assert len(uow.auth_session.saved_sessions) == 1

    session = uow.auth_session.saved_sessions[0]

    assert session.user_id == user.id

    assert session.id is not None

    assert session.refresh_token_hash == ("hashed::raw-refresh-token")

    assert session.revoked_at is None

    assert session.last_used_at is None

    assert session.expires_at - session.created_at == (timedelta(days=30))


# TEST 7: Raw refresh token is not stored in session
def test_login_stores_only_refresh_token_hash():

    (
        use_case,
        _,
        uow,
        _,
        _,
        _,
        _,
    ) = create_test_setup()

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    use_case.execute(data)

    session = uow.auth_session.saved_sessions[0]

    assert session.refresh_token_hash == ("hashed::raw-refresh-token")

    assert session.refresh_token_hash != ("raw-refresh-token")


# TEST 8: JWT receives correct user and session IDs
def test_login_generates_jwt_with_correct_ids():

    (
        use_case,
        user,
        uow,
        _,
        _,
        access_token_service,
        _,
    ) = create_test_setup()

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    use_case.execute(data)

    session = uow.auth_session.saved_sessions[0]

    assert access_token_service.calls[0] == {
        "user_id": user.id,
        "session_id": session.id,
    }


# TEST 9: Password verification receives correct values
def test_login_verifies_password_correctly():

    (
        use_case,
        _,
        _,
        password_hasher,
        _,
        _,
        _,
    ) = create_test_setup()

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    use_case.execute(data)

    assert password_hasher.calls[0] == {
        "password": "MyPassword123!",
        "password_hash": "argon2-hashed-password",
    }


# TEST 10: JWT generation failure rolls back transaction
def test_login_rolls_back_when_jwt_generation_fails():

    (
        use_case,
        _,
        uow,
        _,
        _,
        _,
        _,
    ) = create_test_setup(
        jwt_should_fail=True,
    )

    data = LoginUserInput(
        email="sarah@example.com",
        password="MyPassword123!",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert len(uow.auth_session.saved_sessions) == 1

    assert uow.committed is False

    assert uow.rolled_back is True
