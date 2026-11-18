from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.infrastructure.persistence.models.email_verification_token_model import (
    EmailVerificationToken as EmailVerificationTokenModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_email_verification_token_repository import (
    SQLAlchemyEmailVerificationTokenRepository,
)


# Database fixture
@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(
        engine,
        tables=[
            UserModel.__table__,
            EmailVerificationTokenModel.__table__,
        ],
    )

    with Session(engine) as session:
        yield session

    engine.dispose()


# Helper: create a user in the database
def create_database_user(session, email="sarah@example.com"):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=email,
        password_hash="argon2-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    session.add(user)
    session.flush()

    return user.id


# Helper: return UTC dateTime
def assert_utc_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    assert actual == expected


# Helper: create a domain token
def create_token(
    user_id,
    email="sarah@example.com",
    used_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return EmailVerificationToken(
        id=uuid4(),
        user_id=user_id,
        email=EmailAddress(email),
        token_hash=f"hash-{uuid4().hex}",
        expires_at=now + timedelta(hours=24),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# TEST 1: Add token
def test_add_token(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.add(token)

    result = repository.get_by_hash(token.token_hash)

    assert result is not None
    assert result.id == token.id
    assert result.user_id == user_id
    assert result.email.value == "sarah@example.com"
    assert result.token_hash == token.token_hash


# TEST 2: Get token by hash
def test_get_by_hash_returns_token(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.add(token)

    result = repository.get_by_hash(token.token_hash)

    assert isinstance(result, EmailVerificationToken)
    assert result.token_hash == token.token_hash


# TEST 3: Unknown token returns None
def test_get_by_hash_returns_none(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    result = repository.get_by_hash("unknown-token-hash")

    assert result is None


# TEST 4: Update token state
def test_update_token_state(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.add(token)

    now = datetime.now(timezone.utc)

    token.used_at = now

    repository.update(token)

    db_session.expire_all()

    result = db_session.get(
        EmailVerificationTokenModel,
        token.id,
    )

    assert_utc_datetime(result.used_at, now)
    assert result.revoked_at is None


# TEST 5: Revoke unused tokens
def test_revoke_unused_tokens(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = create_database_user(db_session)

    now = datetime.now(timezone.utc)

    active_token = create_token(user_id)

    used_token = create_token(
        user_id,
        used_at=now,
    )

    already_revoked_token = create_token(
        user_id,
        revoked_at=now,
    )

    repository.add(active_token)
    repository.add(used_token)
    repository.add(already_revoked_token)

    revoked_time = datetime.now(timezone.utc)

    repository.revoke_unused_for_user(
        user_id,
        EmailAddress("SARAH@example.com"),
        revoked_time,
    )

    db_session.expire_all()

    active_result = db_session.get(
        EmailVerificationTokenModel,
        active_token.id,
    )

    used_result = db_session.get(
        EmailVerificationTokenModel,
        used_token.id,
    )

    revoked_result = db_session.get(
        EmailVerificationTokenModel,
        already_revoked_token.id,
    )

    assert_utc_datetime(
        active_result.revoked_at,
        revoked_time,
    )
    assert used_result.revoked_at is None
    assert_utc_datetime(revoked_result.revoked_at, now)


# TEST 6: Update nonexistent token
def test_update_nonexistent_token(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = uuid4()

    token = create_token(user_id)

    with pytest.raises(LookupError):
        repository.update(token)


def test_get_by_hash_for_update_returns_token(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    user_id = create_database_user(db_session)
    token = create_token(user_id)

    repository.add(token)

    result = repository.get_by_hash_for_update(token.token_hash)

    assert result is not None
    assert result.id == token.id
    assert result.user_id == user_id
    assert result.token_hash == token.token_hash


def test_get_by_hash_for_update_returns_none(db_session):

    repository = SQLAlchemyEmailVerificationTokenRepository(db_session)

    result = repository.get_by_hash_for_update("nonexistent-hash")

    assert result is None


def test_get_by_hash_for_update_uses_row_lock():

    session = MagicMock(spec=Session)
    session.scalar.return_value = None

    repository = SQLAlchemyEmailVerificationTokenRepository(session)

    repository.get_by_hash_for_update("test-hash")

    statement = session.scalar.call_args.args[0]

    compiled_sql = str(statement.compile(dialect=postgresql.dialect()))

    assert "FOR UPDATE" in compiled_sql
