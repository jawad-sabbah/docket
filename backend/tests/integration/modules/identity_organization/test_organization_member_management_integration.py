"""
DOC-28: Organization Member Management API Integration Tests.

Integration coverage:
    - Organization member listing.
    - Individual member details.
    - Pending invitation listing.
    - Database-level pagination.
    - Organization context resolution (DOC-22).
    - Real RBAC authorization (DOC-23).
    - Organization isolation (DOC-24).
    - Sensitive information exclusion.

Testing strategy:
    - Real FastAPI application.
    - Real SQLAlchemy repositories.
    - Real SQLAlchemy Unit of Work.
    - Real DOC-28 use cases.
    - Real organization context resolution.
    - Real authorization service.
    - Isolated SQLite database.
    - Deterministic authenticated test identity.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.use_cases.get_organization_member import (
    GetOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.list_organization_members import (
    ListOrganizationMembers,
)
from app.modules.identity_organization.application.use_cases.list_pending_invitations import (
    ListPendingInvitations,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.infrastructure.persistence.models.invitation_model import (
    Invitation as InvitationModel,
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
    get_current_user,
    get_list_organization_members,
    get_list_pending_invitations,
    get_resolve_organization_context,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_organization_member as get_organization_member_use_case,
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
            InvitationModel.__table__,
        ],
    )

    test_session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    yield test_session_factory

    engine.dispose()


# ============================================================
# API TEST ENVIRONMENT
# ============================================================


@pytest.fixture
def member_management_api(db_session_factory):

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides.clear()

    auth_state = {
        "current_user": None,
    }

    def uow_factory():

        return SQLAlchemyUnitOfWork(
            session_factory=db_session_factory,
        )

    # --------------------------------------------------------
    # Authentication override
    # --------------------------------------------------------

    def get_test_current_user():

        current_user = auth_state["current_user"]

        if current_user is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        return current_user

    app.dependency_overrides[get_current_user] = get_test_current_user

    # --------------------------------------------------------
    # Real organization context resolution
    # --------------------------------------------------------

    def get_test_organization_context_use_case():

        return ResolveOrganizationContext(
            unit_of_work_factory=uow_factory,
        )

    app.dependency_overrides[get_resolve_organization_context] = (
        get_test_organization_context_use_case
    )

    # --------------------------------------------------------
    # Real DOC-28 use cases
    # --------------------------------------------------------

    def get_test_list_members_use_case():

        return ListOrganizationMembers(
            unit_of_work_factory=uow_factory,
        )

    def get_test_get_member_use_case():

        return GetOrganizationMember(
            unit_of_work_factory=uow_factory,
        )

    def get_test_list_invitations_use_case():

        return ListPendingInvitations(
            unit_of_work_factory=uow_factory,
        )

    app.dependency_overrides[get_list_organization_members] = (
        get_test_list_members_use_case
    )

    app.dependency_overrides[get_organization_member_use_case] = (
        get_test_get_member_use_case
    )

    app.dependency_overrides[get_list_pending_invitations] = (
        get_test_list_invitations_use_case
    )

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "db_session_factory": db_session_factory,
                "auth_state": auth_state,
                "uow_factory": uow_factory,
            }

    finally:
        app.dependency_overrides.clear()

        app.dependency_overrides.update(original_overrides)


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_identity(
    db_session_factory,
    *,
    role=MembershipRole.OWNER,
    organization_name="Test Organization",
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()

    organization_id = uuid4()

    membership_id = uuid4()

    full_name = "Test User"

    email = f"{uuid4().hex}@example.com"

    with db_session_factory() as session:
        user = UserModel(
            id=user_id,
            full_name=full_name,
            email=email,
            password_hash="test-password-hash",
            is_active=True,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )

        organization = OrganizationModel(
            id=organization_id,
            name=organization_name,
            slug=f"org-{uuid4().hex[:12]}",
            status="active",
            created_at=now,
            updated_at=now,
        )

        session.add(user)

        session.add(organization)

        session.flush()

        membership = MembershipModel(
            id=membership_id,
            user_id=user_id,
            organization_id=organization_id,
            role=role.value,
            status="active",
            created_at=now,
            updated_at=now,
        )

        session.add(membership)

        session.commit()

    return {
        "user_id": user_id,
        "organization_id": organization_id,
        "membership_id": membership_id,
        "full_name": full_name,
        "email": email,
    }


def create_member(
    db_session_factory,
    organization_id,
    *,
    role=MembershipRole.EDITOR,
    status="active",
    created_at=None,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now

    user_id = uuid4()

    membership_id = uuid4()

    full_name = f"Employee {uuid4().hex[:6]}"

    email = f"{uuid4().hex}@example.com"

    with db_session_factory() as session:
        user = UserModel(
            id=user_id,
            full_name=full_name,
            email=email,
            password_hash="test-password-hash",
            is_active=True,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )

        session.add(user)

        session.flush()

        membership = MembershipModel(
            id=membership_id,
            user_id=user_id,
            organization_id=organization_id,
            role=role.value,
            status=status,
            created_at=created_at,
            updated_at=now,
        )

        session.add(membership)

        session.commit()

    return {
        "user_id": user_id,
        "membership_id": membership_id,
        "full_name": full_name,
        "email": email,
    }


def create_invitation(
    db_session_factory,
    identity,
    *,
    status=InvitationStatus.PENDING,
    invited_email=None,
    created_at=None,
    expires_at=None,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now - timedelta(days=1)

    expires_at = expires_at or now + timedelta(days=6)

    invitation_status = status.value

    invitation_id = uuid4()

    with db_session_factory() as session:
        invitation = InvitationModel(
            id=invitation_id,
            organization_id=identity["organization_id"],
            invited_email=(invited_email or f"{uuid4().hex}@example.com"),
            invited_by_membership_id=identity["membership_id"],
            assigned_role=MembershipRole.CONTRIBUTOR.value,
            token_hash=uuid4().hex * 2,
            status=invitation_status,
            expires_at=expires_at,
            accepted_at=(now if status == InvitationStatus.ACCEPTED else None),
            revoked_at=(now if status == InvitationStatus.REVOKED else None),
            expired_at=(now if status == InvitationStatus.EXPIRED else None),
            created_at=created_at,
            updated_at=now,
        )

        session.add(invitation)

        session.commit()

    return invitation_id


# ============================================================
# AUTHENTICATION HELPERS
# ============================================================


def authenticate_as(
    member_management_api,
    identity,
):

    member_management_api["auth_state"]["current_user"] = AuthenticateUserOutput(
        user_id=identity["user_id"],
        session_id=uuid4(),
        full_name=identity["full_name"],
        email=identity["email"],
    )


def organization_headers(identity):

    return {"X-Organization-ID": str(identity["organization_id"])}


# ============================================================
# DATABASE VERIFICATION HELPERS
# ============================================================


def get_membership_record(
    db_session_factory,
    membership_id,
):

    with db_session_factory() as session:
        return session.get(
            MembershipModel,
            membership_id,
        )


# ============================================================
# TEST 1: MEMBER LISTING END-TO-END
# ============================================================


def test_list_organization_members_end_to_end(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    member_a = create_member(
        db_session_factory,
        organization_a["organization_id"],
    )

    inactive_member_a = create_member(
        db_session_factory,
        organization_a["organization_id"],
        status="inactive",
    )

    member_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        member_management_api,
        organization_a,
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["pagination"]["total_items"] == 3

    assert len(body["items"]) == 3

    returned_user_ids = {item["user_id"] for item in body["items"]}

    assert str(organization_a["user_id"]) in returned_user_ids

    assert str(member_a["user_id"]) in returned_user_ids

    assert str(inactive_member_a["user_id"]) in returned_user_ids

    assert str(member_b["user_id"]) not in returned_user_ids

    inactive_result = next(
        item
        for item in body["items"]
        if item["user_id"] == str(inactive_member_a["user_id"])
    )

    assert inactive_result["status"] == "inactive"


# ============================================================
# TEST 2: MEMBER LISTING PAGINATION
# ============================================================


def test_list_organization_members_pagination(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    base_time = datetime.now(timezone.utc) - timedelta(days=5)

    for index in range(4):
        create_member(
            db_session_factory,
            identity["organization_id"],
            created_at=base_time + timedelta(minutes=index),
        )

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/members?page=2&page_size=2",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 2

    assert body["pagination"] == {
        "page": 2,
        "page_size": 2,
        "total_items": 5,
        "total_pages": 3,
        "has_next": True,
        "has_previous": True,
    }


# ============================================================
# TEST 3: MEMBER DETAILS END-TO-END
# ============================================================


def test_get_organization_member_end_to_end(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    member = create_member(
        db_session_factory,
        identity["organization_id"],
    )

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        (f"/api/v1/organizations/members/{member['membership_id']}"),
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["membership_id"] == str(member["membership_id"])

    assert body["user_id"] == str(member["user_id"])

    assert body["full_name"] == member["full_name"]

    assert body["email"] == member["email"]

    assert body["role"] == "editor"

    assert body["status"] == "active"


# ============================================================
# TEST 4: CROSS-ORGANIZATION MEMBER ACCESS IS REJECTED
# ============================================================


def test_cross_organization_member_details_are_rejected(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    member_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        member_management_api,
        organization_a,
    )

    response = client.get(
        (f"/api/v1/organizations/members/{member_b['membership_id']}"),
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")


# ============================================================
# TEST 5: NONEXISTENT MEMBER RETURNS 404
# ============================================================


def test_nonexistent_member_returns_404(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        f"/api/v1/organizations/members/{uuid4()}",
        headers=organization_headers(identity),
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")


# ============================================================
# TEST 6: PENDING INVITATIONS END-TO-END
# ============================================================


def test_list_pending_invitations_end_to_end(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    now = datetime.now(timezone.utc)

    pending_id = create_invitation(
        db_session_factory,
        identity,
        invited_email="pending@example.com",
        status=InvitationStatus.PENDING,
    )

    create_invitation(
        db_session_factory,
        identity,
        invited_email="expired@example.com",
        status=InvitationStatus.PENDING,
        created_at=now - timedelta(days=8),
        expires_at=now - timedelta(days=1),
    )

    create_invitation(
        db_session_factory,
        identity,
        invited_email="accepted@example.com",
        status=InvitationStatus.ACCEPTED,
    )

    create_invitation(
        db_session_factory,
        identity,
        invited_email="revoked@example.com",
        status=InvitationStatus.REVOKED,
    )

    create_invitation(
        db_session_factory,
        identity,
        invited_email="expired-status@example.com",
        status=InvitationStatus.EXPIRED,
    )

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["pagination"]["total_items"] == 1

    assert len(body["items"]) == 1

    invitation = body["items"][0]

    assert invitation["invitation_id"] == str(pending_id)

    assert invitation["invited_email"] == "pending@example.com"

    assert invitation["assigned_role"] == "contributor"

    assert invitation["status"] == "pending"

    assert invitation["invited_by"]["user_id"] == str(identity["user_id"])

    assert invitation["invited_by"]["full_name"] == (identity["full_name"])

    assert invitation["invited_by"]["email"] == identity["email"]


# ============================================================
# TEST 7: PENDING INVITATIONS ARE ORGANIZATION-SCOPED
# ============================================================


def test_pending_invitations_cross_organization_isolation(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    invitation_a = create_invitation(
        db_session_factory,
        organization_a,
        invited_email="organization-a@example.com",
    )

    create_invitation(
        db_session_factory,
        organization_b,
        invited_email="organization-b@example.com",
    )

    authenticate_as(
        member_management_api,
        organization_a,
    )

    response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["pagination"]["total_items"] == 1

    assert body["items"][0]["invitation_id"] == str(invitation_a)

    assert body["items"][0]["invited_email"] == ("organization-a@example.com")


# ============================================================
# TEST 8: PENDING INVITATION PAGINATION
# ============================================================


def test_pending_invitations_pagination(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    for index in range(5):
        create_invitation(
            db_session_factory,
            identity,
            invited_email=f"employee{index}@example.com",
        )

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/invitations?page=2&page_size=2",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 2

    assert body["pagination"]["page"] == 2

    assert body["pagination"]["page_size"] == 2

    assert body["pagination"]["total_items"] == 5

    assert body["pagination"]["total_pages"] == 3

    assert body["pagination"]["has_next"] is True

    assert body["pagination"]["has_previous"] is True


# ============================================================
# TEST 9: EMPTY PENDING INVITATIONS
# ============================================================


def test_pending_invitations_empty(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["items"] == []

    assert body["pagination"]["total_items"] == 0

    assert body["pagination"]["total_pages"] == 0

    assert body["pagination"]["has_next"] is False


# ============================================================
# TEST 10: OWNER CAN ACCESS MEMBER MANAGEMENT
# ============================================================


def test_owner_can_access_member_management(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(
        db_session_factory,
        role=MembershipRole.OWNER,
    )

    authenticate_as(
        member_management_api,
        identity,
    )

    members_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(identity),
    )

    invitations_response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert members_response.status_code == 200

    assert invitations_response.status_code == 200


# ============================================================
# TEST 11: ADMINISTRATOR CAN ACCESS MEMBER MANAGEMENT
# ============================================================


def test_administrator_can_access_member_management(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    authenticate_as(
        member_management_api,
        identity,
    )

    members_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(identity),
    )

    invitations_response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert members_response.status_code == 200

    assert invitations_response.status_code == 200


# ============================================================
# TEST 12: UNAUTHORIZED ROLES CANNOT VIEW MEMBERS
# ============================================================


@pytest.mark.parametrize(
    "role",
    [
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_unauthorized_roles_cannot_view_members(
    member_management_api,
    role,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    member = create_member(
        db_session_factory,
        owner["organization_id"],
        role=role,
    )

    member_identity = {
        **member,
        "organization_id": owner["organization_id"],
    }

    authenticate_as(
        member_management_api,
        member_identity,
    )

    members_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(member_identity),
    )

    invitations_response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(member_identity),
    )

    assert members_response.status_code == 403

    assert invitations_response.status_code == 403


# ============================================================
# TEST 13: UNAUTHENTICATED REQUEST IS REJECTED
# ============================================================


def test_member_management_requires_authentication(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    members_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(identity),
    )

    invitations_response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert members_response.status_code == 401

    assert invitations_response.status_code == 401


# ============================================================
# TEST 14: USER CANNOT SELECT ANOTHER ORGANIZATION
# WITHOUT MEMBERSHIP
# ============================================================


def test_organization_context_rejects_unauthorized_organization(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(
        member_management_api,
        organization_a,
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(organization_b),
    )

    assert response.status_code == 403


# ============================================================
# TEST 15: CLIENT CANNOT OVERRIDE ORGANIZATION VIA QUERY PARAM
# ============================================================


def test_client_supplied_organization_id_does_not_override_context(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    member_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        member_management_api,
        organization_a,
    )

    response = client.get(
        (
            "/api/v1/organizations/members"
            f"?organization_id={organization_b['organization_id']}"
        ),
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 200

    body = response.json()

    returned_user_ids = {item["user_id"] for item in body["items"]}

    assert str(organization_a["user_id"]) in returned_user_ids

    assert str(member_b["user_id"]) not in returned_user_ids

    assert body["pagination"]["total_items"] == 1


# ============================================================
# TEST 16: INACTIVE MEMBERSHIP CANNOT ACCESS ORGANIZATION
# ============================================================


def test_inactive_membership_cannot_access_member_management(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    inactive_member = create_member(
        db_session_factory,
        owner["organization_id"],
        role=MembershipRole.ADMINISTRATOR,
        status="inactive",
    )

    inactive_identity = {
        **inactive_member,
        "organization_id": owner["organization_id"],
    }

    authenticate_as(
        member_management_api,
        inactive_identity,
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(inactive_identity),
    )

    assert response.status_code == 403


# ============================================================
# TEST 17: INVALID PAGINATION IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "query",
    [
        "?page=0",
        "?page=-1",
        "?page_size=0",
        "?page_size=101",
    ],
)
def test_member_listing_invalid_pagination(
    member_management_api,
    query,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        f"/api/v1/organizations/members{query}",
        headers=organization_headers(identity),
    )

    assert response.status_code == 422


# ============================================================
# TEST 18: SENSITIVE MEMBERSHIP DATA IS NOT EXPOSED
# ============================================================


def test_member_listing_does_not_expose_sensitive_data(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    member = response.json()["items"][0]

    assert set(member.keys()) == {
        "membership_id",
        "user_id",
        "full_name",
        "email",
        "role",
        "status",
        "joined_at",
    }

    assert "password_hash" not in response.text

    assert "access_token" not in response.text

    assert "refresh_token" not in response.text


# ============================================================
# TEST 19: SENSITIVE INVITATION DATA IS NOT EXPOSED
# ============================================================


def test_pending_invitation_listing_does_not_expose_tokens(
    member_management_api,
):

    client = member_management_api["client"]

    db_session_factory = member_management_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    create_invitation(
        db_session_factory,
        identity,
    )

    authenticate_as(
        member_management_api,
        identity,
    )

    response = client.get(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    invitation = response.json()["items"][0]

    assert set(invitation.keys()) == {
        "invitation_id",
        "invited_email",
        "assigned_role",
        "status",
        "invited_by",
        "created_at",
        "expires_at",
    }

    assert "token_hash" not in response.text

    assert "raw_token" not in response.text

    assert "password_hash" not in response.text
