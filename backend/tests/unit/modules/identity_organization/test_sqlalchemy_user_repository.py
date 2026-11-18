from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.modules.identity_organization.domain.entities.user import User as DomainUser
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    UserModel.__table__.create(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


# Helper: return UTC dateTime
def assert_utc_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    assert actual == expected


def create_user():

    now = datetime.now(timezone.utc)

    return DomainUser(
        id=uuid4(),
        full_name="Jawad Sabbah",
        email=EmailAddress("jawad@example.com"),
        password_hash="hashed_password",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def test_save_user(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    user = create_user()

    repository.save(user)

    saved_user = db_session.get(UserModel, user.id)

    assert saved_user is not None
    assert saved_user.full_name == "Jawad Sabbah"
    assert saved_user.email == "jawad@example.com"
    assert saved_user.password_hash == "hashed_password"


def test_get_by_email_returns_user(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    user = create_user()

    repository.save(user)

    result = repository.get_by_email(EmailAddress("JAWAD@example.com"))

    assert result is not None
    assert isinstance(result, DomainUser)
    assert result.id == user.id
    assert result.email.value == "jawad@example.com"


def test_get_by_email_returns_none(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    result = repository.get_by_email(EmailAddress("unknown@example.com"))

    assert result is None


def test_get_by_id_returns_user(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    user = create_user()

    repository.save(user)

    result = repository.get_by_id(user.id)

    assert result is not None
    assert isinstance(result, DomainUser)
    assert result.id == user.id
    assert result.full_name == user.full_name
    assert result.email.value == user.email.value


def test_get_by_id_returns_none(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    result = repository.get_by_id(uuid4())

    assert result is None


def test_update_user_email_verified_at(db_session):

    repository = SQLAlchemyUserRepository(db_session)

    user = create_user()

    repository.save(user)

    now = datetime.now(timezone.utc)

    user.email_verified_at = now
    user.updated_at = now

    repository.update(user)

    db_session.expire_all()

    result = db_session.get(UserModel, user.id)

    assert result is not None
    assert_utc_datetime(result.email_verified_at, now)
    assert_utc_datetime(result.updated_at, now)
