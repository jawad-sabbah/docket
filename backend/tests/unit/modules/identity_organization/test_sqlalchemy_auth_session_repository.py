from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession as DomainAuthSession,
)
from app.modules.identity_organization.infrastructure.persistence.models.auth_session_model import (
    AuthSession as AuthSessionModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_auth_session_repository import (
    SQLAlchemyAuthSessionRepository,
)


# Helper: Create database user
def create_database_user(db_session):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=f"sarah-{uuid4().hex[:8]}@example.com",
        password_hash="hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=now,
    )

    db_session.add(user)
    db_session.flush()

    return user.id


def assert_same_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    if expected.tzinfo is None:
        expected = expected.replace(tzinfo=timezone.utc)

    assert actual == expected


# Helper: Create domain session
def create_session(user_id):

    now = datetime.now(timezone.utc)

    return DomainAuthSession(
        id=uuid4(),
        user_id=user_id,
        refresh_token_hash=f"hashed-refresh-{uuid4().hex}",
        expires_at=now + timedelta(days=30),
        created_at=now,
        user_agent="Chrome on Windows",
        ip_address="127.0.0.1",
        last_used_at=None,
        revoked_at=None,
    )


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False,
        },
        poolclass=StaticPool,
    )

    Base.metadata.create_all(
        engine,
        tables=[
            UserModel.__table__,
            AuthSessionModel.__table__,
        ],
    )

    with Session(engine) as session:
        yield session

    engine.dispose()


# TEST 1: Save authentication session
def test_save_auth_session(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    db_session.flush()
    db_session.expire_all()

    result = db_session.get(
        AuthSessionModel,
        session.id,
    )

    assert result is not None
    assert result.id == session.id
    assert result.user_id == user_id

    assert result.refresh_token_hash == session.refresh_token_hash

    assert result.user_agent == "Chrome on Windows"
    assert result.ip_address == "127.0.0.1"

    assert result.last_used_at is None
    assert result.revoked_at is None


# TEST 2: Get session by ID
def test_get_auth_session_by_id(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    result = repository.get_by_id(session.id)

    assert result is not None
    assert isinstance(result, DomainAuthSession)

    assert result.id == session.id
    assert result.user_id == user_id

    assert result.refresh_token_hash == session.refresh_token_hash


# TEST 3: Return None when session does not exist
def test_get_auth_session_by_id_not_found(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    result = repository.get_by_id(uuid4())

    assert result is None


# TEST 4: Get session by ID with row locking
def test_get_auth_session_by_id_for_update(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    result = repository.get_by_id_for_update(session.id)

    assert result is not None
    assert result.id == session.id
    assert result.user_id == user_id


# TEST 5: Get session by refresh token hash
def test_get_auth_session_by_refresh_token_hash_for_update(
    db_session,
):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    result = repository.get_by_refresh_token_hash_for_update(session.refresh_token_hash)

    assert result is not None
    assert result.id == session.id

    assert result.refresh_token_hash == session.refresh_token_hash


# TEST 6: Unknown refresh token hash
def test_get_auth_session_by_unknown_refresh_token_hash(
    db_session,
):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    result = repository.get_by_refresh_token_hash_for_update(
        "unknown-refresh-token-hash"
    )

    assert result is None


# TEST 7: Update refresh token hash
def test_update_auth_session_refresh_token_hash(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    new_hash = "new-hashed-refresh-token"

    now = datetime.now(timezone.utc)

    session.rotate_refresh_token(
        new_token_hash=new_hash,
        now=now,
    )

    repository.update(session)

    db_session.expire_all()

    result = db_session.get(
        AuthSessionModel,
        session.id,
    )

    assert result.refresh_token_hash == new_hash
    assert_same_datetime(result.last_used_at, now)


# TEST 8: Update session revocation
def test_update_auth_session_revocation(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    now = datetime.now(timezone.utc)

    session.revoke(now)

    repository.update(session)

    db_session.expire_all()

    result = db_session.get(
        AuthSessionModel,
        session.id,
    )

    assert_same_datetime(result.revoked_at, now)


# TEST 9: Update last used timestamp
def test_update_auth_session_last_used_at(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    repository.save(session)

    now = datetime.now(timezone.utc)

    session.last_used_at = now

    repository.update(session)

    db_session.expire_all()

    result = db_session.get(
        AuthSessionModel,
        session.id,
    )

    assert_same_datetime(result.last_used_at, now)


# TEST 10: Update nonexistent session
def test_update_nonexistent_auth_session(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = create_database_user(db_session)

    session = create_session(user_id)

    with pytest.raises(LookupError):
        repository.update(session)


# TEST: Revoke all sessions belonging to a user
def test_revoke_all_sessions_for_user(db_session):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = uuid4()

    session_one = create_session(user_id=user_id)
    session_two = create_session(user_id=user_id)

    repository.save(session_one)
    repository.save(session_two)

    revoked_at = datetime.now(timezone.utc)

    repository.revoke_all_for_user(
        user_id=user_id,
        revoked_at=revoked_at,
    )

    db_session.expire_all()

    result_one = db_session.get(
        AuthSessionModel,
        session_one.id,
    )

    result_two = db_session.get(
        AuthSessionModel,
        session_two.id,
    )

    assert_same_datetime(
        result_one.revoked_at,
        revoked_at,
    )

    assert_same_datetime(
        result_two.revoked_at,
        revoked_at,
    )


# TEST: Do not modify sessions belonging to another user
def test_revoke_all_sessions_does_not_affect_other_users(
    db_session,
):

    repository = SQLAlchemyAuthSessionRepository(db_session)

    user_id = uuid4()
    another_user_id = uuid4()

    session_one = create_session(user_id=user_id)
    session_two = create_session(user_id=another_user_id)

    repository.save(session_one)
    repository.save(session_two)

    revoked_at = datetime.now(timezone.utc)

    repository.revoke_all_for_user(
        user_id=user_id,
        revoked_at=revoked_at,
    )

    db_session.expire_all()

    other_session = db_session.get(
        AuthSessionModel,
        session_two.id,
    )

    assert other_session.revoked_at is None
