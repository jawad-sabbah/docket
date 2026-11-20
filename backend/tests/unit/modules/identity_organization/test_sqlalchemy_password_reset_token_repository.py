from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken as DomainPasswordResetToken,
)
from app.modules.identity_organization.infrastructure.persistence.models.password_reset_token_model import (
    PasswordResetToken as PasswordResetTokenModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_password_reset_token_repository import (
    SQLAlchemyPasswordResetTokenRepository,
)


# Database fixture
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
            PasswordResetTokenModel.__table__,
        ],
    )

    with Session(engine) as session:
        yield session

    engine.dispose()


# Helper: Compare timezone-aware datetimes
def assert_same_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    if expected.tzinfo is None:
        expected = expected.replace(tzinfo=timezone.utc)

    assert actual == expected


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


# Helper: Create Domain token
def create_token(
    user_id,
    used_at=None,
    revoked_at=None,
    expires_at=None,
):

    now = datetime.now(timezone.utc)

    return DomainPasswordResetToken(
        id=uuid4(),
        user_id=user_id,
        token_hash=f"hashed-reset-{uuid4().hex}",
        expires_at=(expires_at if expires_at is not None else now + timedelta(hours=1)),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# TEST 1: Save password reset token
def test_save_password_reset_token(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.save(token)

    db_session.flush()
    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        token.id,
    )

    assert result is not None
    assert result.id == token.id
    assert result.user_id == user_id
    assert result.token_hash == token.token_hash

    assert result.used_at is None
    assert result.revoked_at is None


# TEST 2: Get token by hash
def test_get_password_reset_token_by_hash(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.save(token)

    result = repository.get_by_token_hash_for_update(token.token_hash)

    assert result is not None

    assert isinstance(
        result,
        DomainPasswordResetToken,
    )

    assert result.id == token.id
    assert result.user_id == user_id
    assert result.token_hash == token.token_hash


# TEST 3: Unknown token hash
def test_get_password_reset_token_not_found(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    result = repository.get_by_token_hash_for_update("unknown-token-hash")

    assert result is None


# TEST 4: Get token using locked lookup
def test_get_password_reset_token_for_update(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.save(token)

    result = repository.get_by_token_hash_for_update(token.token_hash)

    assert result is not None
    assert result.id == token.id
    assert result.user_id == user_id


# TEST 5: Revoke unused tokens for user
def test_revoke_unused_tokens_for_user(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    unused_token = create_token(user_id)

    repository.save(unused_token)

    now = datetime.now(timezone.utc)

    repository.revoke_unused_for_user(
        user_id=user_id,
        revoked_at=now,
    )

    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        unused_token.id,
    )

    assert result.revoked_at is not None

    assert_same_datetime(
        result.revoked_at,
        now,
    )


# TEST 6: Used tokens must not be revoked
def test_revoke_does_not_affect_used_tokens(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    used_at = datetime.now(timezone.utc)

    token = create_token(
        user_id,
        used_at=used_at,
    )

    repository.save(token)

    now = datetime.now(timezone.utc)

    repository.revoke_unused_for_user(
        user_id=user_id,
        revoked_at=now,
    )

    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        token.id,
    )

    assert result.revoked_at is None

    assert_same_datetime(
        result.used_at,
        used_at,
    )


# TEST 7: Already revoked tokens must not be modified
def test_revoke_does_not_affect_already_revoked_tokens(
    db_session,
):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    original_revocation = datetime.now(timezone.utc)

    token = create_token(
        user_id,
        revoked_at=original_revocation,
    )

    repository.save(token)

    new_revocation = original_revocation + timedelta(minutes=5)

    repository.revoke_unused_for_user(
        user_id=user_id,
        revoked_at=new_revocation,
    )

    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        token.id,
    )

    assert_same_datetime(
        result.revoked_at,
        original_revocation,
    )


# TEST 8: Update token usage
def test_update_password_reset_token_used_at(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.save(token)

    now = datetime.now(timezone.utc)

    token.mark_used(now)

    repository.update(token)

    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        token.id,
    )

    assert_same_datetime(
        result.used_at,
        now,
    )

    assert result.revoked_at is None


# TEST 9: Update token revocation
def test_update_password_reset_token_revoked_at(db_session):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    repository.save(token)

    now = datetime.now(timezone.utc)

    token.revoke(now)

    repository.update(token)

    db_session.expire_all()

    result = db_session.get(
        PasswordResetTokenModel,
        token.id,
    )

    assert_same_datetime(
        result.revoked_at,
        now,
    )

    assert result.used_at is None


# TEST 10: Update nonexistent token
def test_update_nonexistent_password_reset_token(
    db_session,
):

    repository = SQLAlchemyPasswordResetTokenRepository(db_session)

    user_id = create_database_user(db_session)

    token = create_token(user_id)

    with pytest.raises(LookupError):
        repository.update(token)
