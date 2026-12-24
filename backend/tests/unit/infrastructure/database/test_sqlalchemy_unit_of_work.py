from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from app.infrastructure.database.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWorkBase,
)


class FakeUnitOfWork(SQLAlchemyUnitOfWorkBase):
    def _initialize_repositories(self) -> None:
        self.repository_session = self._session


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
    return FakeUnitOfWork(session_factory=session_factory)


# ============================================================
# TEST 1: ENTER CREATES SESSION
# ============================================================


def test_enter_creates_session(uow, session_factory, mock_session):

    with uow as work:
        session_factory.assert_called_once()
        assert work._session is mock_session


# ============================================================
# TEST 2: REPOSITORY INITIALIZATION USES SHARED SESSION
# ============================================================


def test_initialize_repositories_uses_shared_session(
    uow,
    mock_session,
):

    with uow as work:
        assert work.repository_session is mock_session
        assert work.repository_session is work._session


# ============================================================
# TEST 3: COMMIT
# ============================================================


def test_commit_calls_session_commit(uow, mock_session):

    with uow as work:
        work.commit()

    mock_session.commit.assert_called_once()


# ============================================================
# TEST 4: ROLLBACK
# ============================================================


def test_rollback_calls_session_rollback(uow, mock_session):

    with uow as work:
        work.rollback()

    mock_session.rollback.assert_called_once()


# ============================================================
# TEST 5: EXIT ROLLS BACK UNCOMMITTED TRANSACTION
# ============================================================


def test_exit_rolls_back_uncommitted_transaction(
    uow,
    mock_session,
):

    mock_session.in_transaction.return_value = True

    with uow:
        pass

    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


# ============================================================
# TEST 6: EXIT CLOSES SESSION
# ============================================================


def test_exit_closes_session(uow, mock_session):

    with uow:
        pass

    mock_session.close.assert_called_once()


# ============================================================
# TEST 7: COMMIT WITHOUT ENTER RAISES ERROR
# ============================================================


def test_commit_without_enter_raises_error(uow):

    with pytest.raises(RuntimeError):
        uow.commit()


# ============================================================
# TEST 8: ROLLBACK WITHOUT ENTER RAISES ERROR
# ============================================================


def test_rollback_without_enter_raises_error(uow):

    with pytest.raises(RuntimeError):
        uow.rollback()


# ============================================================
# TEST 9: PREVENT DOUBLE ENTER
# ============================================================


def test_double_enter_raises_error(uow, mock_session):

    uow.__enter__()

    with pytest.raises(
        RuntimeError,
        match="already been started",
    ):
        uow.__enter__()

    uow.__exit__(None, None, None)


# ============================================================
# TEST 10: CLOSE SESSION IF INITIALIZATION FAILS
# ============================================================


def test_initialization_failure_closes_session(mock_session):

    class FailingUnitOfWork(SQLAlchemyUnitOfWorkBase):
        def _initialize_repositories(self) -> None:
            raise ValueError("Repository initialization failed.")

    failing_uow = FailingUnitOfWork(
        session_factory=lambda: mock_session,
    )

    with pytest.raises(
        ValueError,
        match="Repository initialization failed",
    ):
        failing_uow.__enter__()

    mock_session.close.assert_called_once()
    assert failing_uow._session is None
