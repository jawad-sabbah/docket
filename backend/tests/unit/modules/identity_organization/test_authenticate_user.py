from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserInput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.application.use_cases.authenticate_user import (
    AuthenticateUser,
)
from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.exceptions import (
    EmailNotVerifiedError,
    InactiveUserError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


# Fake User Repository
class FakeUserRepository:
    def __init__(self, user=None):

        self.user = user
        self.looked_up_ids = []

    def get_by_id(self, user_id):

        self.looked_up_ids.append(user_id)

        if self.user is None:
            return None

        if self.user.id == user_id:
            return self.user

        return None


# Fake Auth Session Repository
class FakeAuthSessionRepository:
    def __init__(self, session=None):

        self.session = session
        self.looked_up_ids = []

    def get_by_id(self, session_id):

        self.looked_up_ids.append(session_id)

        if self.session is None:
            return None

        if self.session.id == session_id:
            return self.session

        return None


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(self, user=None, session=None):

        self.users = FakeUserRepository(user)

        self.auth_session = FakeAuthSessionRepository(session)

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


# Fake Access Token Service
class FakeAccessTokenService:
    def __init__(self, payload=None, should_fail=False):

        self.payload = payload
        self.should_fail = should_fail
        self.verified_tokens = []

    def verify(self, token):

        self.verified_tokens.append(token)

        if self.should_fail:
            raise InvalidAccessTokenError("Access token is invalid or expired.")

        return self.payload


# Helper: Create User
def create_user(
    is_active=True,
    email_verified=True,
):

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="argon2-hashed-password",
        is_active=is_active,
        created_at=now,
        updated_at=now,
        email_verified_at=now if email_verified else None,
    )


# Helper: Create Session
def create_session(
    user_id,
    expires_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return AuthSession(
        id=uuid4(),
        user_id=user_id,
        refresh_token_hash="hashed-refresh-token",
        expires_at=expires_at or now + timedelta(days=30),
        created_at=now,
        user_agent="Chrome on Windows",
        ip_address="127.0.0.1",
        last_used_at=None,
        revoked_at=revoked_at,
    )


# Test Setup
def create_test_setup(
    user=None,
    session=None,
    payload=None,
    jwt_should_fail=False,
):

    if user is None and session is None:
        user = create_user()
        session = create_session(user.id)

    elif session is None:
        session = create_session(user.id)

    if payload is None:
        payload = {
            "sub": str(user.id),
            "sid": str(session.id),
        }

    uow = FakeUnitOfWork(user, session)

    access_token_service = FakeAccessTokenService(
        payload=payload,
        should_fail=jwt_should_fail,
    )

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = AuthenticateUser(
        unit_of_work_factory=unit_of_work_factory,
        access_token_service=access_token_service,
    )

    return (
        use_case,
        user,
        session,
        uow,
        access_token_service,
        factory_calls,
    )


# TEST 1: Successful authentication
def test_authenticate_user_success():

    (
        use_case,
        user,
        session,
        uow,
        access_token_service,
        _,
    ) = create_test_setup()

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    result = use_case.execute(data)

    assert result.user_id == user.id
    assert result.session_id == session.id

    assert result.full_name == "Sarah Haddad"
    assert result.email == "sarah@example.com"

    assert access_token_service.verified_tokens == ["valid-access-jwt"]

    assert uow.committed is False
    assert uow.rolled_back is False


# TEST 2: Invalid JWT
def test_authenticate_user_invalid_jwt():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        jwt_should_fail=True,
    )

    data = AuthenticateUserInput(
        access_token="invalid-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == []
    assert uow.auth_session.looked_up_ids == []

    assert uow.committed is False
    assert uow.rolled_back is False


# TEST 3: Malformed JWT claims
def test_authenticate_user_invalid_claims():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        payload={
            "sub": "invalid-user-uuid",
            "sid": "invalid-session-uuid",
        }
    )

    data = AuthenticateUserInput(
        access_token="validly-signed-but-invalid-claims",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.auth_session.looked_up_ids == []


# TEST 4: Session does not exist
def test_authenticate_user_session_not_found():

    user = create_user()

    payload = {
        "sub": str(user.id),
        "sid": str(uuid4()),
    }

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=None,
        payload=payload,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == []


# TEST 5: Session belongs to another user
def test_authenticate_user_session_owner_mismatch():

    user = create_user()

    another_user_id = uuid4()

    session = create_session(another_user_id)

    payload = {
        "sub": str(user.id),
        "sid": str(session.id),
    }

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
        payload=payload,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == []


# TEST 6: Expired session
def test_authenticate_user_expired_session():

    user = create_user()

    session = create_session(
        user.id,
        expires_at=(datetime.now(timezone.utc) - timedelta(seconds=10)),
    )

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == []


# TEST 7: Revoked session
def test_authenticate_user_revoked_session():

    user = create_user()

    session = create_session(
        user.id,
        revoked_at=(datetime.now(timezone.utc) - timedelta(minutes=5)),
    )

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == []


# TEST 8: User does not exist
def test_authenticate_user_not_found():

    session = create_session(uuid4())

    payload = {
        "sub": str(session.user_id),
        "sid": str(session.id),
    }

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=None,
        session=session,
        payload=payload,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InvalidAccessTokenError):
        use_case.execute(data)

    assert uow.users.looked_up_ids == [session.user_id]


# TEST 9: Inactive user
def test_authenticate_user_inactive():

    user = create_user(is_active=False)

    session = create_session(user.id)

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(InactiveUserError):
        use_case.execute(data)

    assert uow.committed is False


# TEST 10: Email not verified
def test_authenticate_user_email_not_verified():

    user = create_user(email_verified=False)

    session = create_session(user.id)

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = AuthenticateUserInput(
        access_token="valid-access-jwt",
    )

    with pytest.raises(EmailNotVerifiedError):
        use_case.execute(data)

    assert uow.committed is False
