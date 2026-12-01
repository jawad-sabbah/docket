"""
Integration tests for DOC-23: Centralized RBAC Authorization.

Purpose:
    Verify that Docket correctly enforces role-based permissions
    when authenticated organization members access protected API
    endpoints.

Integration scope:
    These tests exercise the complete authorization request flow:

        HTTP Request
            -> FastAPI TestClient
            -> get_current_user()
            -> get_organization_context()
            -> ResolveOrganizationContext
            -> SQLAlchemyUnitOfWork
            -> SQLAlchemy repositories
            -> require_permission()
            -> CheckPermission
            -> AuthorizationService
            -> Authorization Policy
            -> Role-Permission Mapping

Testing strategy:
    - Use FastAPI TestClient for real HTTP requests.
    - Use the real organization-context dependency from DOC-22.
    - Use the real CheckPermission application use case.
    - Use the real AuthorizationService and authorization policy.
    - Use real SQLAlchemy repositories.
    - Use an isolated in-memory SQLite database.
    - Replace only the authentication use case with a fake
      implementation to isolate JWT and session infrastructure.
    - Register temporary test-only endpoints for every permission.
    - Do not add test endpoints to the production application.

Security coverage:
    - Verify all five approved organization roles.
    - Verify all eleven permission identifiers.
    - Verify unauthorized requests receive HTTP 403.
    - Verify missing authentication is rejected.
    - Verify missing organization context is rejected.
    - Verify inactive memberships cannot access protected endpoints.
    - Verify cross-organization access is rejected.

The expected permission matrix is defined independently in this
test file to ensure the implementation is checked against the
approved business rules rather than against its own mapping.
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
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.permission import (
    Permission,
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
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    require_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_authenticate_user,
    get_resolve_organization_context,
)

# ============================================================
# APPROVED ROLE-PERMISSION MATRIX
# ============================================================

EXPECTED_PERMISSIONS = {
    MembershipRole.OWNER: frozenset(
        {
            Permission.INVITE_MEMBERS,
            Permission.ASSIGN_ROLES,
            Permission.MANAGE_WORKSPACE,
            Permission.UPLOAD_DOCUMENT,
            Permission.VIEW_DOCUMENT,
            Permission.UPDATE_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.REVIEW_INVOICE,
            Permission.VERIFY_INVOICE,
            Permission.USE_AI_ASSISTANT,
            Permission.VIEW_REPORTS,
        }
    ),
    MembershipRole.ADMINISTRATOR: frozenset(
        {
            Permission.MANAGE_WORKSPACE,
            Permission.UPLOAD_DOCUMENT,
            Permission.VIEW_DOCUMENT,
            Permission.UPDATE_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.REVIEW_INVOICE,
            Permission.VERIFY_INVOICE,
            Permission.USE_AI_ASSISTANT,
            Permission.VIEW_REPORTS,
        }
    ),
    MembershipRole.EDITOR: frozenset(
        {
            Permission.UPLOAD_DOCUMENT,
            Permission.VIEW_DOCUMENT,
            Permission.UPDATE_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.REVIEW_INVOICE,
            Permission.VERIFY_INVOICE,
            Permission.USE_AI_ASSISTANT,
            Permission.VIEW_REPORTS,
        }
    ),
    MembershipRole.CONTRIBUTOR: frozenset(
        {
            Permission.UPLOAD_DOCUMENT,
            Permission.VIEW_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.USE_AI_ASSISTANT,
        }
    ),
    MembershipRole.VIEWER: frozenset(
        {
            Permission.VIEW_DOCUMENT,
            Permission.SEARCH_DOCUMENTS,
            Permission.USE_AI_ASSISTANT,
        }
    ),
}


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
    def __init__(self, user_id=None):

        self.user_id = user_id or uuid4()

        self.calls = 0

    def execute(self, data):

        self.calls += 1

        return AuthenticateUserOutput(
            user_id=self.user_id,
            session_id=uuid4(),
            full_name="Test User",
            email="test@example.com",
        )


# ============================================================
# TEST ENDPOINT FACTORY
# ============================================================


def create_permission_endpoint(permission):

    def endpoint():

        return {
            "message": "Permission granted.",
            "permission": permission.value,
        }

    endpoint.__name__ = f"check_{permission.name.lower()}"

    return endpoint


# ============================================================
# FASTAPI APPLICATION FIXTURE
# ============================================================


@pytest.fixture
def test_app(db_session_factory):

    application = FastAPI()

    # Register one protected test endpoint for each permission.
    # These endpoints exist only inside the test application.

    for permission in Permission:
        application.add_api_route(
            path=f"/test/permissions/{permission.name.lower()}",
            endpoint=create_permission_endpoint(permission),
            methods=["GET"],
            dependencies=[Depends(require_permission(permission))],
        )

    # Use the real organization-context use case and repositories
    # with an isolated SQLite database.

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


def create_database_user(db_session_factory):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=uuid4(),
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


def create_database_organization(db_session_factory):

    now = datetime.now(timezone.utc)

    organization = OrganizationModel(
        id=uuid4(),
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
    role,
    status="active",
):

    now = datetime.now(timezone.utc)

    membership = MembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=role.value,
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


def authenticate_user(test_app, user_id):

    fake_use_case = FakeAuthenticateUser(
        user_id=user_id,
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


def permission_endpoint_url(permission):

    return f"/test/permissions/{permission.name.lower()}"


# ============================================================
# TEST 1-5: ALL FIVE ROLES THROUGH REAL HTTP REQUESTS
# ============================================================


@pytest.mark.parametrize(
    "role, expected_permissions",
    list(EXPECTED_PERMISSIONS.items()),
    ids=[role.value for role in EXPECTED_PERMISSIONS],
)
def test_role_permissions_are_enforced_over_http(
    role,
    expected_permissions,
    client,
    test_app,
    db_session_factory,
):

    # Create an authenticated user.
    user_id = create_database_user(db_session_factory)

    # Create the organization.
    organization_id = create_database_organization(db_session_factory)

    # Assign the requested role to the membership.
    create_database_membership(
        db_session_factory,
        user_id,
        organization_id,
        role,
    )

    authenticate_user(
        test_app,
        user_id,
    )

    headers = organization_headers(organization_id)

    # Test all eleven permissions through HTTP.
    for permission in Permission:
        response = client.get(
            permission_endpoint_url(permission),
            headers=headers,
        )

        if permission in expected_permissions:
            assert response.status_code == 200, (
                f"{role.value} should have {permission.value}"
            )

            assert response.json()["permission"] == (permission.value)

        else:
            assert response.status_code == 403, (
                f"{role.value} should NOT have {permission.value}"
            )

            assert response.json()["detail"] == ("Insufficient permissions.")


# ============================================================
# TEST 6: AUTHENTICATION IS REQUIRED
# ============================================================


def test_permission_endpoint_requires_authentication(
    client,
    test_app,
):

    fake_auth = authenticate_user(
        test_app,
        uuid4(),
    )

    response = client.get(
        permission_endpoint_url(Permission.VIEW_DOCUMENT),
        headers={
            "X-Organization-ID": str(uuid4()),
        },
    )

    assert response.status_code == 401

    assert fake_auth.calls == 0


# ============================================================
# TEST 7: ORGANIZATION HEADER IS REQUIRED
# ============================================================


def test_permission_endpoint_requires_organization_header(
    client,
    test_app,
):

    user_id = uuid4()

    fake_auth = authenticate_user(
        test_app,
        user_id,
    )

    response = client.get(
        permission_endpoint_url(Permission.VIEW_DOCUMENT),
        headers={
            "Authorization": "Bearer test-access-token",
        },
    )

    assert response.status_code == 422

    assert fake_auth.calls == 1


# ============================================================
# TEST 8: MEMBERSHIP IS REQUIRED
# ============================================================


def test_permission_endpoint_rejects_missing_membership(
    client,
    test_app,
    db_session_factory,
):

    user_id = create_database_user(db_session_factory)

    organization_id = create_database_organization(db_session_factory)

    authenticate_user(
        test_app,
        user_id,
    )

    response = client.get(
        permission_endpoint_url(Permission.VIEW_DOCUMENT),
        headers=organization_headers(organization_id),
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Organization access denied.")


# ============================================================
# TEST 9: INACTIVE MEMBERSHIP IS REJECTED
# ============================================================


def test_permission_endpoint_rejects_inactive_membership(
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
        MembershipRole.OWNER,
        status="inactive",
    )

    authenticate_user(
        test_app,
        user_id,
    )

    response = client.get(
        permission_endpoint_url(Permission.VIEW_DOCUMENT),
        headers=organization_headers(organization_id),
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Organization access denied.")


# ============================================================
# TEST 10: CROSS-ORGANIZATION ACCESS IS REJECTED
# ============================================================


def test_permission_endpoint_rejects_other_organization(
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
        MembershipRole.OWNER,
    )

    authenticate_user(
        test_app,
        user_id,
    )

    # Attempt to access Organization B.
    response = client.get(
        permission_endpoint_url(Permission.INVITE_MEMBERS),
        headers=organization_headers(organization_b),
    )

    assert response.status_code == 403

    assert response.json()["detail"] == ("Organization access denied.")
