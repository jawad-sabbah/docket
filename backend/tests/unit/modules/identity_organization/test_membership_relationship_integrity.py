"""
DOC-24: Membership Relationship Integrity Tests.

Purpose:
    Verify that database constraints protect the relationship
    between global Docket users and their organization memberships.

Coverage:
    - Users can belong to multiple organizations.
    - Duplicate user-organization memberships are rejected.
    - Memberships cannot reference nonexistent users.
    - Memberships cannot reference nonexistent organizations.

SQLite foreign-key enforcement is explicitly enabled so that
tests exercise the database constraints rather than relying
only on application-level validation.
"""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership as MembershipModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization as OrganizationModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)

# ============================================================
# DATABASE FIXTURE
# ============================================================


@pytest.fixture
def db_session():

    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False,
        },
        poolclass=StaticPool,
    )

    # SQLite does not enable foreign-key enforcement by default.
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):

        cursor = dbapi_connection.cursor()

        cursor.execute("PRAGMA foreign_keys=ON")

        cursor.close()

    Base.metadata.create_all(
        engine,
        tables=[
            UserModel.__table__,
            OrganizationModel.__table__,
            MembershipModel.__table__,
        ],
    )

    with Session(engine) as session:
        yield session

    engine.dispose()


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_database_user(session):

    user = UserModel(
        id=uuid4(),
        full_name="Test User",
        email=f"user-{uuid4().hex}@example.com",
        password_hash="test-password-hash",
        is_active=True,
    )

    session.add(user)

    session.flush()

    return user.id


def create_database_organization(session):

    organization = OrganizationModel(
        id=uuid4(),
        name="Test Organization",
        slug=f"test-org-{uuid4().hex[:8]}",
        status="active",
    )

    session.add(organization)

    session.flush()

    return organization.id


def create_database_membership(
    session,
    user_id,
    organization_id,
):

    membership = MembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role="owner",
        status="active",
    )

    session.add(membership)

    return membership


# ============================================================
# TEST 1: SAME USER CAN BELONG TO DIFFERENT ORGANIZATIONS
# ============================================================


def test_user_can_belong_to_multiple_organizations(db_session):

    user_id = create_database_user(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    create_database_membership(
        db_session,
        user_id,
        organization_a,
    )

    create_database_membership(
        db_session,
        user_id,
        organization_b,
    )

    db_session.commit()

    statement = (
        select(func.count())
        .select_from(MembershipModel)
        .where(MembershipModel.user_id == user_id)
    )

    result = db_session.scalar(statement)

    assert result == 2


# ============================================================
# TEST 2: DUPLICATE MEMBERSHIP IS REJECTED
# ============================================================


def test_duplicate_user_organization_membership_rejected(
    db_session,
):

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    create_database_membership(
        db_session,
        user_id,
        organization_id,
    )

    db_session.commit()

    # Attempt to create a second membership for the same
    # user and organization.

    create_database_membership(
        db_session,
        user_id,
        organization_id,
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


# ============================================================
# TEST 3: MEMBERSHIP CANNOT REFERENCE A NONEXISTENT USER
# ============================================================


def test_membership_rejects_nonexistent_user(db_session):

    organization_id = create_database_organization(db_session)

    create_database_membership(
        db_session,
        uuid4(),
        organization_id,
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


# ============================================================
# TEST 4: MEMBERSHIP CANNOT REFERENCE A NONEXISTENT ORGANIZATION
# ============================================================


def test_membership_rejects_nonexistent_organization(db_session):

    user_id = create_database_user(db_session)

    create_database_membership(
        db_session,
        user_id,
        uuid4(),
    )

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()
