from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from app.infrastructure.database.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWorkBase,
)
from app.modules.document_management.domain.repositories.document_repository import (
    DocumentRepository,
)
from app.modules.document_management.infrastructure.persistence.repositories.sqlalchemy_document_repository import (
    SQLAlchemyDocumentRepository,
)
from app.modules.document_management.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyDocumentUnitOfWork,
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

    return SQLAlchemyDocumentUnitOfWork(session_factory=session_factory)


def test_document_uow_inherits_shared_base(uow):

    assert isinstance(uow, SQLAlchemyUnitOfWorkBase)


def test_enter_initializes_document_repository(
    uow,
    session_factory,
    mock_session,
):

    with uow as work:
        session_factory.assert_called_once()

        assert isinstance(
            work.documents,
            SQLAlchemyDocumentRepository,
        )

        assert work.documents._session is mock_session


def test_document_repository_implements_protocol():

    assert issubclass(
        SQLAlchemyDocumentRepository,
        DocumentRepository,
    )


def test_commit_calls_session_commit(uow, mock_session):

    with uow as work:
        work.commit()

    mock_session.commit.assert_called_once()


def test_rollback_calls_session_rollback(uow, mock_session):

    with uow as work:
        work.rollback()

    mock_session.rollback.assert_called_once()


def test_exit_closes_session(uow, mock_session):

    with uow:
        pass

    mock_session.close.assert_called_once()


def test_exit_rolls_back_uncommitted_transaction(
    uow,
    mock_session,
):

    mock_session.in_transaction.return_value = True

    with uow:
        pass

    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


def test_commit_without_enter_raises_error(uow):

    with pytest.raises(RuntimeError):
        uow.commit()
