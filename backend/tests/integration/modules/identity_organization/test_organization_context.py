"""
Integration tests for DOC-22: Organization Context Resolution.

Purpose:
    Verify that organization-scoped HTTP requests receive a valid
    OrganizationContext only when the authenticated user belongs to
    the requested organization through an active membership.

Integration scope:
    These tests exercise the complete organization-context request flow:

        HTTP Request
            -> FastAPI dependency injection
            -> get_current_user()
            -> get_organization_context()
            -> ResolveOrganizationContext
            -> SQLAlchemyUnitOfWork
            -> SQLAlchemy repositories
            -> Isolated SQLite database

Testing strategy:
    - FastAPI TestClient is used to send real HTTP requests.
    - The actual organization-context dependency is executed.
    - The actual application use case and SQLAlchemy repositories
      are used.
    - Authentication is replaced with a deterministic fake use case
      to isolate organization-context behavior from JWT configuration
      and authentication-session persistence.
    - An in-memory SQLite database is used to ensure test isolation.
    - A temporary test-only endpoint exposes OrganizationContext
      without adding any endpoint to the production application.

Security scenarios:
    Verify authentication requirements, organization identification,
    membership existence, active membership status, and protection
    against manipulated organization identifiers.
"""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership as MembershipModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization as OrganizationModel,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_authenticate_user,
    get_organization_context,
    get_resolve_organization_context,
)

# ============================================================
# DATABASE FIXTURE
# ============================================================


@pytest.fixture
def db_session_factory():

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
            OrganizationModel.__table__,
            MembershipModel.__table__,
        ],
    )

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    yield TestSessionLocal

    engine.dispose()


# ============================================================
# FAKE AUTHENTICATION USE CASE
# ============================================================


class FakeAuthenticateUser:
    def __init__(
        self,
        user_id=None,
        error=None,
    ):

        self.user_id = user_id or uuid4()
        self.error = error

        self.calls = 0
        self.received_data = None

    def execute(self, data):

        self.calls += 1
        self.received_data = data

        if self.error is not None:
            raise self.error

        return AuthenticateUserOutput(
            user_id=self.user_id,
            session_id=uuid4(),
            full_name="Test User",
            email="test@example.com",
        )


# ============================================================
# TEST APPLICATION FIXTURE
# ============================================================


@pytest.fixture
def test_app(db_session_factory):

    application = FastAPI()

    # Test-only endpoint used to exercise the organization
    # context dependency through a real HTTP request.
    @application.get("/test/organization-context")
    def read_organization_context(
        context: OrganizationContext = Depends(get_organization_context),
    ):

        return {
            "user_id": str(context.user_id),
            "organization_id": str(context.organization_id),
            "membership_id": str(context.membership_id),
            "role": context.role.value,
        }

    # Use the real application use case and repositories,
    # but inject the isolated SQLite session factory.
    application.dependency_overrides[get_resolve_organization_context] = lambda: (
        ResolveOrganizationContext(
            unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
                session_factory=db_session_factory
            )
        )
    )

    yield application

    application.dependency_overrides.clear()


@pytest.fixture
def client(test_app):

    with TestClient(test_app) as test_client:
        yield test_client


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_database_user(
    db_session_factory,
    user_id=None,
):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=user_id or uuid4(),
        full_name="Test User",
        email=f"user-{uuid4().hex}@example.com",
        password_hash="test-password-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=now,
    )

    with db_session_factory() as session:
        session.add(user)
        session.commit()

    return user.id


def create_database_organization(
    db_session_factory,
    organization_id=None,
):

    now = datetime.now(timezone.utc)

    organization = OrganizationModel(
        id=organization_id or uuid4(),
        name="Test Organization",
        slug=f"test-org-{uuid4().hex[:8]}",
        status="active",
        created_at=now,
        updated_at=now,
    )

    with db_session_factory() as session:
        session.add(organization)
        session.commit()

    return organization.id


def create_database_membership(
    db_session_factory,
    user_id,
    organization_id,
    status="active",
):

    now = datetime.now(timezone.utc)

    membership = MembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=MembershipRole.EDITOR.value,
        status=status,
        created_at=now,
        updated_at=now,
    )

    with db_session_factory() as session:
        session.add(membership)
        session.commit()

    return membership.id


# ============================================================
# AUTHENTICATION HELPER
# ============================================================


def authenticate_user(
    test_app,
    user_id=None,
    error=None,
):

    fake_use_case = FakeAuthenticateUser(
        user_id=user_id,
        error=error,
    )

    test_app.dependency_overrides[get_authenticate_user] = lambda: fake_use_case

    return fake_use_case


# ============================================================
# REQUEST HELPERS
# ============================================================


def organization_headers(organization_id):

    return {
        "Authorization": "Bearer test-access-token",
        "X-Organization-ID": str(organization_id),
    }


def assert_organization_access_denied(response):

    assert response.status_code == 403

    assert response.json()["detail"] == ("Organization access denied.")


# ============================================================
# TEST 1: SUCCESSFUL ORGANIZATION CONTEXT RESOLUTION
# ============================================================


def test_organization_context_success(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_id = create_database_organization(db_session_factory)

    membership_id = create_database_membership(
        db_session_factory,
        user_id,
        organization_id,
    )

    fake_auth = authenticate_user(
        test_app,
        user_id=user_id,
    )

    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_id),
    )

    assert response.status_code == 200

    assert response.json() == {
        "user_id": str(user_id),
        "organization_id": str(organization_id),
        "membership_id": str(membership_id),
        "role": "editor",
    }

    assert fake_auth.calls == 1

    assert fake_auth.received_data.access_token == ("test-access-token")


# ============================================================
# TEST 2: MISSING AUTHENTICATION
# ============================================================


def test_organization_context_missing_authentication(
    client,
    test_app,
):

    fake_auth = authenticate_user(test_app)

    response = client.get(
        "/test/organization-context",
        headers={
            "X-Organization-ID": str(uuid4()),
        },
    )

    assert response.status_code == 401

    assert response.json()["detail"] == ("Authentication required.")

    assert response.headers["www-authenticate"] == "Bearer"

    assert fake_auth.calls == 0


# ============================================================
# TEST 3: INVALID ACCESS TOKEN
# ============================================================


def test_organization_context_invalid_token(
    client,
    test_app,
):

    fake_auth = authenticate_user(
        test_app,
        error=InvalidAccessTokenError("Access token is invalid or expired."),
    )

    response = client.get(
        "/test/organization-context",
        headers={
            "Authorization": "Bearer invalid-token",
            "X-Organization-ID": str(uuid4()),
        },
    )

    assert response.status_code == 401

    assert response.json()["detail"] == ("Could not validate credentials.")

    assert fake_auth.calls == 1


# ============================================================
# TEST 4: MISSING ORGANIZATION HEADER
# ============================================================


def test_organization_context_missing_header(
    client,
    test_app,
):

    authenticate_user(test_app)

    response = client.get(
        "/test/organization-context",
        headers={
            "Authorization": "Bearer test-access-token",
        },
    )

    assert response.status_code == 422


# ============================================================
# TEST 5: INVALID ORGANIZATION UUID
# ============================================================


def test_organization_context_invalid_uuid(
    client,
    test_app,
):

    authenticate_user(test_app)

    response = client.get(
        "/test/organization-context",
        headers={
            "Authorization": "Bearer test-access-token",
            "X-Organization-ID": "invalid-uuid",
        },
    )

    assert response.status_code == 422


# ============================================================
# TEST 6: USER DOES NOT EXIST IN DATABASE
# ============================================================


def test_organization_context_user_not_found(
    client,
    test_app,
    db_session_factory,
):

    user_id = uuid4()

    organization_id = create_database_organization(db_session_factory)

    authenticate_user(
        test_app,
        user_id=user_id,
    )

    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_id),
    )

    assert_organization_access_denied(response)


# ============================================================
# TEST 7: ORGANIZATION DOES NOT EXIST
# ============================================================


def test_organization_context_organization_not_found(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_id = uuid4()

    authenticate_user(
        test_app,
        user_id=user_id,
    )

    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_id),
    )

    assert_organization_access_denied(response)


# ============================================================
# TEST 8: USER HAS NO MEMBERSHIP
# ============================================================


def test_organization_context_membership_not_found(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_id = create_database_organization(db_session_factory)

    authenticate_user(
        test_app,
        user_id=user_id,
    )

    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_id),
    )

    assert_organization_access_denied(response)


# ============================================================
# TEST 9: INACTIVE MEMBERSHIP
# ============================================================


def test_organization_context_inactive_membership(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_id = create_database_organization(db_session_factory)

    create_database_membership(
        db_session_factory,
        user_id,
        organization_id,
        status="inactive",
    )

    authenticate_user(
        test_app,
        user_id=user_id,
    )

    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_id),
    )

    assert_organization_access_denied(response)


# ============================================================
# TEST 10: USER CANNOT ACCESS ANOTHER ORGANIZATION
# ============================================================


def test_organization_context_rejects_manipulated_organization_id(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_a = create_database_organization(db_session_factory)

    organization_b = create_database_organization(db_session_factory)

    # The user belongs only to Organization A.
    create_database_membership(
        db_session_factory,
        user_id,
        organization_a,
    )

    authenticate_user(
        test_app,
        user_id=user_id,
    )

    # The user attempts to access Organization B
    # by manipulating the organization request header.
    response = client.get(
        "/test/organization-context",
        headers=organization_headers(organization_b),
    )

    assert_organization_access_denied(response)
