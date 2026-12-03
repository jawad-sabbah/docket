from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_email_verification_token_repository import (
    SQLAlchemyEmailVerificationTokenRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_invitation_repository import (
    SQLAlchemyInvitationRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_membership_repository import (
    SQLAlchemyMembershipRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_organization_repository import (
    SQLAlchemyOrganizationRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_password_reset_token_repository import (
    SQLAlchemyPasswordResetTokenRepository,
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


# TEST: Unit of Work initializes PasswordResetTokenRepository
def test_unit_of_work_initializes_password_reset_tokens_repository():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert isinstance(
            uow.password_reset_tokens,
            SQLAlchemyPasswordResetTokenRepository,
        )


# TEST: PasswordResetTokenRepository uses the same session
def test_password_reset_tokens_repository_uses_same_session():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert uow.password_reset_tokens._session is (uow._session)

        assert uow.password_reset_tokens._session is (fake_session)


# TEST 1: Unit of Work initializes OrganizationRepository
def test_unit_of_work_initializes_organization_repository():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert isinstance(
            uow.organizations,
            SQLAlchemyOrganizationRepository,
        )


# TEST 2: OrganizationRepository uses the same session
def test_organization_repository_uses_same_session():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert uow.organizations._session is uow._session

        assert uow.organizations._session is fake_session


# TEST  Unit of Work initializes MembershipRepository
def test_unit_of_work_initializes_membership_repository():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert isinstance(
            uow.memberships,
            SQLAlchemyMembershipRepository,
        )


# TEST  MembershipRepository uses the same session
def test_membership_repository_uses_same_session():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert uow.memberships._session is uow._session

        assert uow.memberships._session is fake_session


# ============================================================
# TEST: UNIT OF WORK INITIALIZES INVITATION REPOSITORY
# ============================================================


def test_unit_of_work_initializes_invitation_repository():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert isinstance(
            uow.invitations,
            SQLAlchemyInvitationRepository,
        )


# ============================================================
# TEST: INVITATION REPOSITORY USES SAME SESSION
# ============================================================


def test_invitation_repository_uses_same_session():

    fake_session = MagicMock(spec=Session)

    uow = SQLAlchemyUnitOfWork(
        session_factory=lambda: fake_session,
    )

    with uow:
        assert uow.invitations._session is uow._session

        assert uow.invitations._session is fake_session
