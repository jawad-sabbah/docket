from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.modules.identity_organization.application.dto.auth_dto import (
    LogoutUserInput,
)
from app.modules.identity_organization.application.use_cases.logout_user import (
    LogoutUser,
)
from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession,
)


# Fake Auth Session Repository
class FakeAuthSessionRepository:
    def __init__(self, session=None):

        self.session = session
        self.lookup_hashes = []
        self.updated_sessions = []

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
    def __init__(self, session=None):

        self.auth_session = FakeAuthSessionRepository(session)

        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if not self.committed:
            self.rollback()

        return False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


# Fake Token Service
class FakeTokenService:
    def __init__(self):

        self.hashed_tokens = []

    def hash_token(self, token):

        self.hashed_tokens.append(token)

        return f"hashed::{token}"


# Helper: Create Authentication Session
def create_session(revoked_at=None):

    now = datetime.now(timezone.utc)

    return AuthSession(
        id=uuid4(),
        user_id=uuid4(),
        refresh_token_hash="hashed::raw-refresh-token",
        expires_at=now + timedelta(days=30),
        created_at=now,
        user_agent="Chrome on Windows",
        ip_address="127.0.0.1",
        last_used_at=None,
        revoked_at=revoked_at,
    )


# Test Setup
def create_test_setup(session=None):

    uow = FakeUnitOfWork(session)

    token_service = FakeTokenService()

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = LogoutUser(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
    )

    return use_case, uow, token_service, factory_calls


# TEST 1: Successful logout
def test_logout_user_success():

    session = create_session()

    (
        use_case,
        uow,
        token_service,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    result = use_case.execute(data)

    assert result is None

    assert session.revoked_at is not None

    assert session.is_valid_at(datetime.now(timezone.utc)) is False

    assert uow.committed is True
    assert uow.rolled_back is False

    assert len(uow.auth_session.updated_sessions) == 1


# TEST 2: Unknown refresh token
def test_logout_user_unknown_token():

    (
        use_case,
        uow,
        token_service,
        _,
    ) = create_test_setup()

    data = LogoutUserInput(
        refresh_token="unknown-refresh-token",
    )

    result = use_case.execute(data)

    assert result is None

    assert uow.committed is False

    assert uow.auth_session.updated_sessions == []

    assert token_service.hashed_tokens == ["unknown-refresh-token"]


# TEST 3: Already revoked session
def test_logout_user_already_revoked_session():

    original_revocation = datetime.now(timezone.utc)

    session = create_session(
        revoked_at=original_revocation,
    )

    (
        use_case,
        uow,
        _,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    result = use_case.execute(data)

    assert result is None

    assert session.revoked_at == original_revocation

    assert uow.auth_session.updated_sessions == []

    assert uow.committed is False


# TEST 4: Refresh token is hashed before lookup
def test_logout_hashes_refresh_token():

    session = create_session()

    (
        use_case,
        uow,
        token_service,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    use_case.execute(data)

    assert token_service.hashed_tokens == ["raw-refresh-token"]

    assert uow.auth_session.lookup_hashes == ["hashed::raw-refresh-token"]


# TEST 5: Session is retrieved using row locking
def test_logout_uses_locked_session_lookup():

    session = create_session()

    (
        use_case,
        uow,
        _,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    use_case.execute(data)

    assert len(uow.auth_session.lookup_hashes) == 1

    assert uow.auth_session.lookup_hashes[0] == (session.refresh_token_hash)


# TEST 6: Correct session is updated
def test_logout_updates_correct_session():

    session = create_session()

    (
        use_case,
        uow,
        _,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    use_case.execute(data)

    assert len(uow.auth_session.updated_sessions) == 1

    updated_session = uow.auth_session.updated_sessions[0]

    assert updated_session.id == session.id

    assert updated_session.user_id == session.user_id

    assert updated_session.revoked_at is not None


# TEST 7: Transaction is committed
def test_logout_commits_transaction():

    session = create_session()

    (
        use_case,
        uow,
        _,
        _,
    ) = create_test_setup(session)

    data = LogoutUserInput(
        refresh_token="raw-refresh-token",
    )

    use_case.execute(data)

    assert uow.committed is True

    assert uow.rolled_back is False


# TEST 8: Empty refresh token
def test_logout_empty_refresh_token():

    (
        use_case,
        uow,
        token_service,
        factory_calls,
    ) = create_test_setup()

    data = LogoutUserInput(
        refresh_token="",
    )

    result = use_case.execute(data)

    assert result is None

    assert factory_calls == []

    assert token_service.hashed_tokens == []

    assert uow.committed is False
