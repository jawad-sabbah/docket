"""
Integration tests for DOC-24: Multi-Organization Tenant Isolation.

Purpose:
    Verify that organization-scoped membership operations cannot
    retrieve or expose records belonging to another organization.

Integration scope:
    HTTP Request
        -> FastAPI TestClient
        -> Authentication dependency (DOC-22)
        -> OrganizationContext resolution (DOC-22)
        -> SQLAlchemyUnitOfWork
        -> SQLAlchemyMembershipRepository
        -> Organization-scoped database queries (DOC-24)

Testing strategy:
    - Use real FastAPI HTTP requests.
    - Use the actual OrganizationContext dependency.
    - Use the actual ResolveOrganizationContext use case.
    - Use real SQLAlchemy repositories and Unit of Work.
    - Use an isolated in-memory SQLite database.
    - Replace only the authentication use case with a fake.
    - Use temporary test-only endpoints.
    - Do not add endpoints to the production application.

Security coverage:
    - Membership lists are organization-scoped.
    - Membership counts are organization-scoped.
    - Membership lookup validates organization ownership.
    - Cross-organization membership access is rejected.
    - Users can discover their own multiple workspaces.
    - Inactive memberships cannot access an organization.
    - Unauthenticated requests are rejected.
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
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
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_authenticate_user,
    get_current_user,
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

    # Explicitly enable SQLite foreign-key enforcement.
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

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    yield TestSessionLocal

    engine.dispose()


# ============================================================
# FAKE AUTHENTICATION
# ============================================================


class FakeAuthenticateUser:

    def __init__(self, user_id=None, error=None):

        self.user_id = user_id
        self.error = error
        self.calls = 0

    def execute(self, data):

        self.calls += 1

        if self.error is not None:
            raise self.error

        return AuthenticateUserOutput(
            user_id=self.user_id,
            session_id=uuid4(),
            full_name="Test User",
            email="test@example.com",
        )

def authenticate_user(test_app, user_id):

    fake_use_case = FakeAuthenticateUser(user_id)

    test_app.dependency_overrides[get_authenticate_user] = lambda: fake_use_case

    return fake_use_case


# ============================================================
# TEST APPLICATION
# ============================================================


@pytest.fixture
def test_app(db_session_factory):

    application = FastAPI()

    # --------------------------------------------------------
    # TEST ENDPOINT: LIST ORGANIZATION MEMBERSHIPS
    # --------------------------------------------------------

    @application.get("/test/tenant/memberships")
    def list_organization_memberships(
        context: OrganizationContext = Depends(get_organization_context),
    ):

        with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
            memberships = uow.memberships.get_all_by_organization(
                context.organization_id
            )

            count = uow.memberships.count_by_organization(context.organization_id)

            return {
                "organization_id": str(context.organization_id),
                "count": count,
                "memberships": [
                    {
                        "id": str(item.id),
                        "user_id": str(item.user_id),
                        "organization_id": str(item.organization_id),
                        "role": item.role.value,
                    }
                    for item in memberships
                ],
            }

    # --------------------------------------------------------
    # TEST ENDPOINT: GET MEMBERSHIP BY ID
    # --------------------------------------------------------

    @application.get("/test/tenant/memberships/{membership_id}")
    def get_organization_membership(
        membership_id: UUID,
        context: OrganizationContext = Depends(get_organization_context),
    ):

        with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
            membership = uow.memberships.get_by_id_for_organization(
                membership_id=membership_id,
                organization_id=context.organization_id,
            )

            if membership is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Membership not found.",
                )

            return {
                "id": str(membership.id),
                "user_id": str(membership.user_id),
                "organization_id": str(membership.organization_id),
                "role": membership.role.value,
            }

    # --------------------------------------------------------
    # TEST ENDPOINT: WORKSPACE DISCOVERY
    # --------------------------------------------------------

    @application.get("/test/tenant/workspaces")
    def list_user_workspaces(
        current_user: AuthenticateUserOutput = Depends(get_current_user),
    ):

        with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
            memberships = uow.memberships.get_all_by_user(current_user.user_id)

            return {
                "user_id": str(current_user.user_id),
                "workspaces": [
                    {
                        "organization_id": str(item.organization_id),
                        "role": item.role.value,
                    }
                    for item in memberships
                ],
            }

    # --------------------------------------------------------
    # USE REAL ORGANIZATION CONTEXT RESOLUTION
    # --------------------------------------------------------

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


def create_database_user(db_session_factory, name):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=uuid4(),
        full_name=name,
        email=f"{uuid4().hex}@example.com",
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


def create_database_organization(db_session_factory, name):

    now = datetime.now(timezone.utc)

    organization = OrganizationModel(
        id=uuid4(),
        name=name,
        slug=f"org-{uuid4().hex[:12]}",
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
    role,
    membership_status="active",
):

    now = datetime.now(timezone.utc)

    membership = MembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=role.value,
        status=membership_status,
        created_at=now,
        updated_at=now,
    )

    with db_session_factory() as session:
        session.add(membership)
        session.commit()

    return membership.id


# ============================================================
# REQUEST HELPERS
# ============================================================


def organization_headers(organization_id):

    return {
        "Authorization": "Bearer test-access-token",
        "X-Organization-ID": str(organization_id),
    }


# ============================================================
# SHARED MULTI-ORGANIZATION DATA
# ============================================================


@pytest.fixture
def multi_organization_data(db_session_factory):

    # Create three global users.
    ahmad = create_database_user(
        db_session_factory,
        "Ahmad",
    )

    sarah = create_database_user(
        db_session_factory,
        "Sarah",
    )

    ali = create_database_user(
        db_session_factory,
        "Ali",
    )

    # Create two organizations.
    organization_a = create_database_organization(
        db_session_factory,
        "ABC Restaurant",
    )

    organization_b = create_database_organization(
        db_session_factory,
        "XYZ Construction",
    )

    # Ahmad belongs to both organizations with different roles.
    ahmad_membership_a = create_database_membership(
        db_session_factory,
        ahmad,
        organization_a,
        MembershipRole.OWNER,
    )

    ahmad_membership_b = create_database_membership(
        db_session_factory,
        ahmad,
        organization_b,
        MembershipRole.VIEWER,
    )

    # Sarah belongs only to Organization A.
    sarah_membership_a = create_database_membership(
        db_session_factory,
        sarah,
        organization_a,
        MembershipRole.EDITOR,
    )

    # Ali belongs only to Organization B.
    ali_membership_b = create_database_membership(
        db_session_factory,
        ali,
        organization_b,
        MembershipRole.OWNER,
    )

    return {
        "ahmad": ahmad,
        "sarah": sarah,
        "ali": ali,
        "organization_a": organization_a,
        "organization_b": organization_b,
        "ahmad_membership_a": ahmad_membership_a,
        "ahmad_membership_b": ahmad_membership_b,
        "sarah_membership_a": sarah_membership_a,
        "ali_membership_b": ali_membership_b,
    }


# ============================================================
# TEST 1: ORGANIZATION A ONLY SEES ITS MEMBERSHIPS
# ============================================================


def test_organization_a_only_sees_its_memberships(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    response = client.get(
        "/test/tenant/memberships",
        headers=organization_headers(data["organization_a"]),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["organization_id"] == str(data["organization_a"])

    assert result["count"] == 2

    returned_ids = {item["id"] for item in result["memberships"]}

    assert returned_ids == {
        str(data["ahmad_membership_a"]),
        str(data["sarah_membership_a"]),
    }

    assert str(data["ahmad_membership_b"]) not in returned_ids
    assert str(data["ali_membership_b"]) not in returned_ids


# ============================================================
# TEST 2: ORGANIZATION B ONLY SEES ITS MEMBERSHIPS
# ============================================================


def test_organization_b_only_sees_its_memberships(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    response = client.get(
        "/test/tenant/memberships",
        headers=organization_headers(data["organization_b"]),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["organization_id"] == str(data["organization_b"])

    assert result["count"] == 2

    returned_ids = {item["id"] for item in result["memberships"]}

    assert returned_ids == {
        str(data["ahmad_membership_b"]),
        str(data["ali_membership_b"]),
    }

    assert str(data["ahmad_membership_a"]) not in returned_ids
    assert str(data["sarah_membership_a"]) not in returned_ids


# ============================================================
# TEST 3: MEMBERSHIP COUNTS ARE ISOLATED
# ============================================================


def test_membership_counts_are_isolated(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    response_a = client.get(
        "/test/tenant/memberships",
        headers=organization_headers(data["organization_a"]),
    )

    response_b = client.get(
        "/test/tenant/memberships",
        headers=organization_headers(data["organization_b"]),
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    assert response_a.json()["count"] == 2
    assert response_b.json()["count"] == 2

    assert (response_a.json()["count"] + response_b.json()["count"]) == 4


# ============================================================
# TEST 4: CROSS-ORGANIZATION MEMBERSHIP LOOKUP IS REJECTED
# ============================================================


def test_cannot_retrieve_another_organizations_membership(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    # Ahmad selects Organization A but requests Ali's
    # membership from Organization B.

    response = client.get(
        f"/test/tenant/memberships/{data['ali_membership_b']}",
        headers=organization_headers(data["organization_a"]),
    )

    assert response.status_code == 404

    assert response.json()["detail"] == ("Membership not found.")


# ============================================================
# TEST 5: MEMBER CAN RETRIEVE THEIR ORGANIZATION MEMBERSHIP
# ============================================================


def test_can_retrieve_membership_within_own_organization(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    response = client.get(
        f"/test/tenant/memberships/{data['ahmad_membership_a']}",
        headers=organization_headers(data["organization_a"]),
    )

    assert response.status_code == 200

    assert response.json()["id"] == str(data["ahmad_membership_a"])

    assert response.json()["organization_id"] == str(data["organization_a"])


# ============================================================
# TEST 6: USER CAN DISCOVER THEIR OWN WORKSPACES
# ============================================================


def test_user_can_discover_multiple_workspaces(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["ahmad"],
    )

    response = client.get(
        "/test/tenant/workspaces",
        headers={
            "Authorization": "Bearer test-access-token",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["user_id"] == str(data["ahmad"])

    workspaces = {
        item["organization_id"]: item["role"] for item in result["workspaces"]
    }

    assert workspaces == {
        str(data["organization_a"]): "owner",
        str(data["organization_b"]): "viewer",
    }


# ============================================================
# TEST 7: WORKSPACE DISCOVERY DOES NOT EXPOSE OTHER USERS
# ============================================================


def test_workspace_discovery_only_returns_current_users_memberships(
    client,
    test_app,
    multi_organization_data,
):

    data = multi_organization_data

    authenticate_user(
        test_app,
        data["sarah"],
    )

    response = client.get(
        "/test/tenant/workspaces",
        headers={
            "Authorization": "Bearer test-access-token",
        },
    )

    assert response.status_code == 200

    workspaces = response.json()["workspaces"]

    assert len(workspaces) == 1

    assert workspaces[0]["organization_id"] == str(data["organization_a"])

    assert workspaces[0]["role"] == "editor"


# ============================================================
# TEST 8: INACTIVE MEMBERSHIP CANNOT ACCESS ORGANIZATION
# ============================================================


def test_inactive_membership_cannot_access_organization(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(
        db_session_factory,
        "Inactive User",
    )

    organization_id = create_database_organization(
        db_session_factory,
        "Inactive Organization",
    )

    create_database_membership(
        db_session_factory,
        user_id,
        organization_id,
        MembershipRole.OWNER,
        membership_status="inactive",
    )

    authenticate_user(
        test_app,
        user_id,
    )

    response = client.get(
        "/test/tenant/memberships",
        headers=organization_headers(organization_id),
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Organization access denied.")




# ============================================================
# TEST 9: UNAUTHENTICATED USER CANNOT ACCESS TENANT DATA
# ============================================================

def test_unauthenticated_user_cannot_access_tenant_data(
    client,
    test_app,
):

    fake_auth = FakeAuthenticateUser(
        error=InvalidAccessTokenError(
            "Authentication required."
        )
    )

    test_app.dependency_overrides[
        get_authenticate_user
    ] = lambda: fake_auth

    response = client.get(
        "/test/tenant/memberships",
        headers={
            "X-Organization-ID": str(uuid4()),
        },
    )

    assert response.status_code == 401

    assert fake_auth.calls == 0
