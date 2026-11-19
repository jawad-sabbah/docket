from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_email_verification_token_repository import (
    SQLAlchemyEmailVerificationTokenRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)


@pytest.fixture
def mock_session():
    session = MagicMock(spec=Session)
    session.in_transaction.return_value = False
    return session


@pytest.fixture
def session_factory(mock_session):
    return MagicMock(return_value=mock_session)


@pytest.fixture
def uow(session_factory):
    return SQLAlchemyUnitOfWork(session_factory=session_factory)


def test_enter_creates_session_and_repository(uow, session_factory, mock_session):

    with uow as work:
        session_factory.assert_called_once()

        assert isinstance(
            work.users,
            SQLAlchemyUserRepository,
        )

        assert work.users._session is mock_session

        assert isinstance(
            work.email_verification_tokens,
            SQLAlchemyEmailVerificationTokenRepository,
        )

        assert work.email_verification_tokens._session is mock_session


def test_commit_calls_session_commit(uow, mock_session):

    with uow as work:
        work.commit()

    mock_session.commit.assert_called_once()


def test_rollback_calls_session_rollback(uow, mock_session):

    with uow as work:
        work.rollback()

    mock_session.rollback.assert_called_once()


def test_exit_rolls_back_uncommitted_transaction(uow, mock_session):

    mock_session.in_transaction.return_value = True

    uow.__enter__()
    uow.__exit__(None, None, None)

    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


def test_commit_without_enter_raises_error(uow):

    with pytest.raises(RuntimeError):
        uow.commit()
