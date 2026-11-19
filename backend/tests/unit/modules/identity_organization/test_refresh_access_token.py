from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    RefreshAccessTokenInput,
)
from app.modules.identity_organization.application.use_cases.refresh_access_token import (
    RefreshAccessToken,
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

from app.modules.identity_organization.application.exceptions import (
        InvalidRefreshTokenError,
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
        self.updated_sessions = []
        self.lookup_hashes = []

    def get_by_refresh_token_hash_for_update(self, token_hash):

        self.lookup_hashes.append(token_hash)

        if self.session is None:
            return None

        if self.session.refresh_token_hash == token_hash:
            return self.session

        return None

    def update(self, session):

        self.session = session
        self.updated_sessions.append(session)


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(self, user, session):

        self.users = FakeUserRepository(user)

        # Same singular naming as SQLAlchemyUnitOfWork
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


# Fake Token Service
class FakeTokenService:
    def __init__(self):

        self.generated_tokens = []
        self.hashed_tokens = []

    def generate_token(self):

        token = "new-refresh-token"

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

        return "new-access-jwt"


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


# Helper: Create Authentication Session
def create_session(
    user_id,
    expires_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return AuthSession(
        id=uuid4(),
        user_id=user_id,
        refresh_token_hash="hashed::old-refresh-token",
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
    jwt_should_fail=False,
):

    if user is None and session is None:
        user = create_user()
        session = create_session(user.id)

    elif session is None:
        session = create_session(user.id)

    uow = FakeUnitOfWork(user, session)

    token_service = FakeTokenService()

    access_token_service = FakeAccessTokenService(
        should_fail=jwt_should_fail,
    )

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = RefreshAccessToken(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        access_token_service=access_token_service,
        access_token_expires_in_seconds=900,
    )

    return (
        use_case,
        user,
        session,
        uow,
        token_service,
        access_token_service,
        factory_calls,
    )


# TEST 1: Successful refresh
def test_refresh_access_token_success():

    (
        use_case,
        user,
        session,
        uow,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup()

    original_expiration = session.expires_at

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    result = use_case.execute(data)

    assert result.access_token == "new-access-jwt"

    assert result.refresh_token == "new-refresh-token"

    assert result.expires_in == 900

    assert result.refresh_token_expires_in > 0

    assert uow.committed is True
    assert uow.rolled_back is False

    assert session.refresh_token_hash == ("hashed::new-refresh-token")

    assert session.expires_at == original_expiration

    assert session.last_used_at is not None

    assert len(token_service.generated_tokens) == 1

    assert len(access_token_service.calls) == 1

    assert access_token_service.calls[0] == {
        "user_id": user.id,
        "session_id": session.id,
    }


# TEST 2: Unknown refresh token
def test_refresh_access_token_not_found():

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup()

    data = RefreshAccessTokenInput(
        refresh_token="unknown-refresh-token",
    )

    with pytest.raises(InvalidRefreshTokenError):
        use_case.execute(data)

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 3: Expired session
def test_refresh_access_token_expired_session():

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
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(InvalidRefreshTokenError):
        use_case.execute(data)

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 4: Revoked session
def test_refresh_access_token_revoked_session():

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
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(InvalidRefreshTokenError):
        use_case.execute(data)

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 5: User does not exist
def test_refresh_access_token_user_not_found():

    session = create_session(uuid4())

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user=None,
        session=session,
    )

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(InvalidRefreshTokenError):
        use_case.execute(data)

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []

    assert uow.committed is False
    assert uow.rolled_back is True


# TEST 6: Inactive user
def test_refresh_access_token_inactive_user():

    user = create_user(
        is_active=False,
        email_verified=True,
    )

    session = create_session(user.id)

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(InactiveUserError):
        use_case.execute(data)

    assert session.revoked_at is not None

    assert len(uow.auth_session.updated_sessions) == 1

    assert uow.committed is True

    assert uow.rolled_back is False

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []


# TEST 7: Email not verified
def test_refresh_access_token_email_not_verified():

    user = create_user(
        is_active=True,
        email_verified=False,
    )

    session = create_session(user.id)

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        access_token_service,
        _,
    ) = create_test_setup(
        user=user,
        session=session,
    )

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(EmailNotVerifiedError):
        use_case.execute(data)

    assert session.revoked_at is not None

    assert len(uow.auth_session.updated_sessions) == 1

    assert uow.committed is True

    assert uow.rolled_back is False

    assert token_service.generated_tokens == []

    assert access_token_service.calls == []


# TEST 8: Refresh token hash is replaced
def test_refresh_access_token_hash_is_replaced():

    (
        use_case,
        _,
        session,
        _,
        _,
        _,
        _,
    ) = create_test_setup()

    old_hash = session.refresh_token_hash

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    use_case.execute(data)

    assert session.refresh_token_hash != old_hash

    assert session.refresh_token_hash == ("hashed::new-refresh-token")


# TEST 9: Absolute session expiration remains unchanged
def test_refresh_does_not_extend_session_expiration():

    (
        use_case,
        _,
        session,
        _,
        _,
        _,
        _,
    ) = create_test_setup()

    original_expiration = session.expires_at

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    result = use_case.execute(data)

    assert session.expires_at == original_expiration

    assert 0 < result.refresh_token_expires_in <= (timedelta(days=30).total_seconds())


# TEST 10: JWT generation failure rolls back transaction
def test_refresh_rolls_back_when_jwt_generation_fails():

    (
        use_case,
        _,
        session,
        uow,
        token_service,
        _,
        _,
    ) = create_test_setup(
        jwt_should_fail=True,
    )

    original_hash = session.refresh_token_hash

    data = RefreshAccessTokenInput(
        refresh_token="old-refresh-token",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert session.refresh_token_hash == ("hashed::new-refresh-token")

    assert session.refresh_token_hash != original_hash

    assert len(uow.auth_session.updated_sessions) == 1

    assert token_service.generated_tokens == ["new-refresh-token"]

    assert uow.committed is False

    assert uow.rolled_back is True
