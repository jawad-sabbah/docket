"""
DOC-29: Organization Member Management Integration Tests.

Coverage:
    - Real role update and membership removal endpoints.
    - Real SQLAlchemy repositories and Unit of Work.
    - Real organization context resolution (DOC-22).
    - Real authorization service and permission matrix (DOC-23).
    - Organization isolation (DOC-24).
    - Last active Owner protection.
    - Immediate authorization changes.
    - Global user account preservation.
    - Transaction rollback on rejected modifications.

Database:
    Isolated in-memory SQLite.

Note:
    PostgreSQL row-lock concurrency is not verified by SQLite.
"""

from datetime import datetime, timezone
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
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.application.use_cases.update_member_role import (
    UpdateMemberRole,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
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
    get_remove_organization_member,
    get_resolve_organization_context,
    get_update_member_role,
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
def membership_management_api(db_session_factory):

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
    # Authentication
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
    # Real DOC-22 organization context
    # --------------------------------------------------------

    def get_test_resolve_organization_context():

        return ResolveOrganizationContext(
            unit_of_work_factory=uow_factory,
        )

    app.dependency_overrides[get_resolve_organization_context] = (
        get_test_resolve_organization_context
    )

    # --------------------------------------------------------
    # Real DOC-29 role update use case
    # --------------------------------------------------------

    def get_test_update_member_role():

        return UpdateMemberRole(
            unit_of_work_factory=uow_factory,
            permission_checker=CheckPermission(
                authorization_service=AuthorizationService(),
            ),
        )

    app.dependency_overrides[get_update_member_role] = get_test_update_member_role

    # --------------------------------------------------------
    # Real DOC-29 removal use case
    # --------------------------------------------------------

    def get_test_remove_organization_member():

        return RemoveOrganizationMember(
            unit_of_work_factory=uow_factory,
            permission_checker=CheckPermission(
                authorization_service=AuthorizationService(),
            ),
        )

    app.dependency_overrides[get_remove_organization_member] = (
        get_test_remove_organization_member
    )

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "db_session_factory": db_session_factory,
                "auth_state": auth_state,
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
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()

    full_name = "Test Organization Owner"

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
            name="Test Organization",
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
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()
    membership_id = uuid4()

    full_name = f"Employee {uuid4().hex[:8]}"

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


# ============================================================
# AUTHENTICATION HELPERS
# ============================================================


def authenticate_as(
    membership_management_api,
    identity,
):

    membership_management_api["auth_state"]["current_user"] = AuthenticateUserOutput(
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


def get_membership_state(
    db_session_factory,
    membership_id,
):

    with db_session_factory() as session:
        membership = session.get(
            MembershipModel,
            membership_id,
        )

        if membership is None:
            return None

        return {
            "id": membership.id,
            "user_id": membership.user_id,
            "organization_id": membership.organization_id,
            "role": membership.role,
            "status": membership.status,
            "created_at": membership.created_at,
            "updated_at": membership.updated_at,
        }


def get_user_state(
    db_session_factory,
    user_id,
):

    with db_session_factory() as session:
        user = session.get(
            UserModel,
            user_id,
        )

        if user is None:
            return None

        return {
            "id": user.id,
            "email": user.email,
            "is_active": user.is_active,
            "password_hash": user.password_hash,
        }


# ============================================================
# ROLE UPDATE INTEGRATION TESTS
# ============================================================

# ------------------------------------------------------------
# TEST 1: SUCCESSFUL ROLE UPDATE END-TO-END
# ------------------------------------------------------------


def test_update_member_role_end_to_end(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
        role=MembershipRole.EDITOR,
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "contributor",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["acting_user_id"] == str(owner["user_id"])

    assert body["organization_id"] == str(owner["organization_id"])

    assert body["membership_id"] == str(target["membership_id"])

    assert body["previous_role"] == "editor"

    assert body["new_role"] == "contributor"

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["role"] == "contributor"

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 2: ALL FOUR GENERICALLY ASSIGNABLE ROLES
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "new_role",
    [
        MembershipRole.ADMINISTRATOR,
        MembershipRole.EDITOR,
        MembershipRole.CONTRIBUTOR,
        MembershipRole.VIEWER,
    ],
)
def test_owner_can_assign_supported_roles(
    membership_management_api,
    new_role,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": new_role.value,
        },
    )

    assert response.status_code == 200

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["role"] == new_role.value


# ------------------------------------------------------------
# TEST 3: OWNER CANNOT BE ASSIGNED THROUGH GENERIC ENDPOINT
# ------------------------------------------------------------


def test_owner_assignment_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "owner",
        },
    )

    assert response.status_code == 422

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["role"] == "editor"


# ------------------------------------------------------------
# TEST 4: ONLY OWNER CAN ASSIGN ROLES
# ------------------------------------------------------------


@pytest.mark.parametrize(
    ("actor_role", "expected_status"),
    [
        (MembershipRole.OWNER, 200),
        (MembershipRole.ADMINISTRATOR, 403),
        (MembershipRole.EDITOR, 403),
        (MembershipRole.CONTRIBUTOR, 403),
        (MembershipRole.VIEWER, 403),
    ],
)
def test_role_update_permission_matrix(
    membership_management_api,
    actor_role,
    expected_status,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    actor = create_identity(
        db_session_factory,
        role=actor_role,
    )

    target = create_member(
        db_session_factory,
        actor["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        actor,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(actor),
        json={
            "new_role": "viewer",
        },
    )

    assert response.status_code == expected_status

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    if expected_status == 403:
        assert persisted["role"] == "editor"

    else:
        assert persisted["role"] == "viewer"


# ------------------------------------------------------------
# TEST 5: LAST OWNER CANNOT DEMOTE THEMSELVES
# ------------------------------------------------------------


def test_last_owner_cannot_demote_self(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{owner['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "administrator",
        },
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("LAST_ACTIVE_ORGANIZATION_OWNER")

    persisted = get_membership_state(
        db_session_factory,
        owner["membership_id"],
    )

    assert persisted["role"] == "owner"

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 6: OWNER CAN DEMOTE ANOTHER OWNER IF ONE REMAINS
# ------------------------------------------------------------


def test_owner_can_demote_another_owner(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner_a = create_identity(db_session_factory)

    owner_b = create_member(
        db_session_factory,
        owner_a["organization_id"],
        role=MembershipRole.OWNER,
    )

    authenticate_as(
        membership_management_api,
        owner_a,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{owner_b['membership_id']}/role"),
        headers=organization_headers(owner_a),
        json={
            "new_role": "administrator",
        },
    )

    assert response.status_code == 200

    persisted = get_membership_state(
        db_session_factory,
        owner_b["membership_id"],
    )

    assert persisted["role"] == "administrator"

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 7: CROSS-ORGANIZATION ROLE UPDATE IS REJECTED
# ------------------------------------------------------------


def test_cross_organization_role_update_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    target_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target_b['membership_id']}/role"),
        headers=organization_headers(organization_a),
        json={
            "new_role": "contributor",
        },
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")

    persisted = get_membership_state(
        db_session_factory,
        target_b["membership_id"],
    )

    assert persisted["role"] == "editor"


# ------------------------------------------------------------
# TEST 8: ROLE CHANGE AFFECTS SUBSEQUENT AUTHORIZATION
# ------------------------------------------------------------


def test_role_change_takes_effect_immediately(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    another_owner = create_member(
        db_session_factory,
        owner["organization_id"],
        role=MembershipRole.OWNER,
    )

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    # The Owner demotes themselves to Administrator.
    first_response = client.patch(
        (f"/api/v1/organizations/members/{owner['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "administrator",
        },
    )

    assert first_response.status_code == 200

    # The next request resolves the actor's current role
    # from the database, not the previous Owner context.
    second_response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "viewer",
        },
    )

    assert second_response.status_code == 403

    assert another_owner["membership_id"] != owner["membership_id"]

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["role"] == "editor"


# ============================================================
# MEMBER REMOVAL INTEGRATION TESTS
# ============================================================

# ------------------------------------------------------------
# TEST 9: SUCCESSFUL MEMBER REMOVAL
# ------------------------------------------------------------


def test_remove_member_end_to_end(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    administrator = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_member(
        db_session_factory,
        administrator["organization_id"],
        role=MembershipRole.EDITOR,
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["acting_user_id"] == str(administrator["user_id"])

    assert body["organization_id"] == str(administrator["organization_id"])

    assert body["membership_id"] == str(target["membership_id"])

    assert body["previous_role"] == "editor"

    assert body["previous_status"] == "active"

    assert body["new_status"] == "inactive"

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["status"] == "inactive"

    assert persisted["role"] == "editor"


# ------------------------------------------------------------
# TEST 10: OWNER AND ADMINISTRATOR CAN REMOVE MEMBERS
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "actor_role",
    [
        MembershipRole.OWNER,
        MembershipRole.ADMINISTRATOR,
    ],
)
def test_owner_and_administrator_can_remove_members(
    membership_management_api,
    actor_role,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    actor = create_identity(
        db_session_factory,
        role=actor_role,
    )

    target = create_member(
        db_session_factory,
        actor["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        actor,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(actor),
    )

    assert response.status_code == 200

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["status"] == "inactive"


# ------------------------------------------------------------
# TEST 11: REMOVE PERMISSION MATRIX
# ------------------------------------------------------------


@pytest.mark.parametrize(
    ("actor_role", "expected_status"),
    [
        (MembershipRole.OWNER, 200),
        (MembershipRole.ADMINISTRATOR, 200),
        (MembershipRole.EDITOR, 403),
        (MembershipRole.CONTRIBUTOR, 403),
        (MembershipRole.VIEWER, 403),
    ],
)
def test_remove_member_permission_matrix(
    membership_management_api,
    actor_role,
    expected_status,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    actor = create_identity(
        db_session_factory,
        role=actor_role,
    )

    target = create_member(
        db_session_factory,
        actor["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        actor,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(actor),
    )

    assert response.status_code == expected_status

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    if expected_status == 403:
        assert persisted["status"] == "active"

    else:
        assert persisted["status"] == "inactive"


# ------------------------------------------------------------
# TEST 12: ADMINISTRATOR CANNOT REMOVE AN OWNER
# ------------------------------------------------------------


def test_administrator_cannot_remove_owner(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    administrator = create_member(
        db_session_factory,
        owner["organization_id"],
        role=MembershipRole.ADMINISTRATOR,
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{owner['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == (
        "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED"
    )

    persisted = get_membership_state(
        db_session_factory,
        owner["membership_id"],
    )

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 13: LAST ACTIVE OWNER CANNOT REMOVE THEMSELVES
# ------------------------------------------------------------


def test_last_owner_cannot_remove_self(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{owner['membership_id']}"),
        headers=organization_headers(owner),
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("LAST_ACTIVE_ORGANIZATION_OWNER")

    persisted = get_membership_state(
        db_session_factory,
        owner["membership_id"],
    )

    assert persisted["status"] == "active"

    assert persisted["role"] == "owner"


# ------------------------------------------------------------
# TEST 14: OWNER CAN REMOVE ANOTHER OWNER IF ONE REMAINS
# ------------------------------------------------------------


def test_owner_can_remove_another_owner(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner_a = create_identity(db_session_factory)

    owner_b = create_member(
        db_session_factory,
        owner_a["organization_id"],
        role=MembershipRole.OWNER,
    )

    authenticate_as(
        membership_management_api,
        owner_a,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{owner_b['membership_id']}"),
        headers=organization_headers(owner_a),
    )

    assert response.status_code == 200

    persisted = get_membership_state(
        db_session_factory,
        owner_b["membership_id"],
    )

    assert persisted["status"] == "inactive"

    assert persisted["role"] == "owner"

    remaining_owner = get_membership_state(
        db_session_factory,
        owner_a["membership_id"],
    )

    assert remaining_owner["status"] == "active"


# ------------------------------------------------------------
# TEST 15: CROSS-ORGANIZATION MEMBER REMOVAL IS REJECTED
# ------------------------------------------------------------


def test_cross_organization_member_removal_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    target_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target_b['membership_id']}"),
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("ORGANIZATION_MEMBER_NOT_FOUND")

    persisted = get_membership_state(
        db_session_factory,
        target_b["membership_id"],
    )

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 16: ALREADY INACTIVE MEMBERSHIP CANNOT BE REMOVED AGAIN
# ------------------------------------------------------------


def test_already_inactive_membership_cannot_be_removed(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    administrator = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_member(
        db_session_factory,
        administrator["organization_id"],
        status="inactive",
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("MEMBERSHIP_ALREADY_INACTIVE")


# ------------------------------------------------------------
# TEST 17: REMOVAL PRESERVES GLOBAL USER ACCOUNT
# ------------------------------------------------------------


def test_removal_preserves_global_user_account(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    administrator = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_member(
        db_session_factory,
        administrator["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 200

    user = get_user_state(
        db_session_factory,
        target["user_id"],
    )

    assert user is not None

    assert user["id"] == target["user_id"]

    assert user["is_active"] is True

    assert user["password_hash"] == "test-password-hash"

    membership = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert membership["status"] == "inactive"


# ------------------------------------------------------------
# TEST 18: REMOVED MEMBER CANNOT ACCESS ORGANIZATION AGAIN
# ------------------------------------------------------------


def test_removed_member_loses_organization_access(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    administrator = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_member(
        db_session_factory,
        administrator["organization_id"],
    )

    # Administrator removes the target member.
    authenticate_as(
        membership_management_api,
        administrator,
    )

    removal_response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert removal_response.status_code == 200

    # Authenticate as the removed employee.
    authenticate_as(
        membership_management_api,
        target,
    )

    # DOC-22 must reject the inactive membership.
    access_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(administrator),
    )

    assert access_response.status_code == 403


# ------------------------------------------------------------
# TEST 19: SELF-REMOVAL IS ALLOWED WHEN AN OWNER REMAINS
# ------------------------------------------------------------


def test_administrator_can_remove_self_if_owner_remains(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    administrator = create_member(
        db_session_factory,
        owner["organization_id"],
        role=MembershipRole.ADMINISTRATOR,
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{administrator['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 200

    persisted = get_membership_state(
        db_session_factory,
        administrator["membership_id"],
    )

    assert persisted["status"] == "inactive"

    remaining_owner = get_membership_state(
        db_session_factory,
        owner["membership_id"],
    )

    assert remaining_owner["status"] == "active"

    # The removed administrator cannot use the organization
    # context on the next request.
    access_response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(administrator),
    )

    assert access_response.status_code == 403


# ============================================================
# TENANT ISOLATION AND REQUEST VALIDATION
# ============================================================

# ------------------------------------------------------------
# TEST 20: CLIENT CANNOT OVERRIDE ORGANIZATION CONTEXT
# ------------------------------------------------------------


def test_client_cannot_override_organization_context(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    target_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    # Attempt to modify a member from organization B.
    response = client.patch(
        (f"/api/v1/organizations/members/{target_b['membership_id']}/role"),
        headers=organization_headers(organization_a),
        json={
            "new_role": "viewer",
            "organization_id": str(organization_b["organization_id"]),
        },
    )

    # extra="forbid" rejects the client-supplied organization ID.
    assert response.status_code == 422

    persisted = get_membership_state(
        db_session_factory,
        target_b["membership_id"],
    )

    assert persisted["role"] == "editor"


# ------------------------------------------------------------
# TEST 21: USER CANNOT SELECT ANOTHER ORGANIZATION
# ------------------------------------------------------------


def test_user_cannot_access_another_organization_context(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers=organization_headers(organization_b),
    )

    assert response.status_code == 403


# ------------------------------------------------------------
# TEST 22: UNAUTHENTICATED ROLE UPDATE IS REJECTED
# ------------------------------------------------------------


def test_unauthenticated_role_update_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "viewer",
        },
    )

    assert response.status_code == 401


# ------------------------------------------------------------
# TEST 23: UNAUTHENTICATED MEMBER REMOVAL IS REJECTED
# ------------------------------------------------------------


def test_unauthenticated_member_removal_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(owner),
    )

    assert response.status_code == 401

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["status"] == "active"


# ------------------------------------------------------------
# TEST 24: INVALID MEMBERSHIP UUID IS REJECTED
# ------------------------------------------------------------


def test_invalid_membership_uuid_is_rejected(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.delete(
        "/api/v1/organizations/members/invalid-uuid",
        headers=organization_headers(owner),
    )

    assert response.status_code == 422


# ============================================================
# TEST 25: ROLE UPDATE REQUIRES A VALID ORGANIZATION CONTEXT
# ============================================================


def test_role_update_requires_organization_membership(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{organization_b['membership_id']}/role"),
        headers=organization_headers(organization_b),
        json={
            "new_role": "editor",
        },
    )

    assert response.status_code == 403


# ============================================================
# TEST 26: ROLE UPDATE CANNOT MODIFY INACTIVE MEMBERSHIP
# ============================================================


def test_role_update_rejects_inactive_membership(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
        status="inactive",
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "viewer",
        },
    )

    assert response.status_code == 409

    persisted = get_membership_state(
        db_session_factory,
        target["membership_id"],
    )

    assert persisted["role"] == "editor"

    assert persisted["status"] == "inactive"


# ============================================================
# TEST 27: REMOVAL DOES NOT DELETE OTHER ORGANIZATION MEMBERSHIP
# ============================================================


def test_removal_preserves_membership_in_another_organization(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    member_b = create_member(
        db_session_factory,
        organization_b["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        organization_a,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{member_b['membership_id']}"),
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 404

    persisted = get_membership_state(
        db_session_factory,
        member_b["membership_id"],
    )

    assert persisted["status"] == "active"


# ============================================================
# TEST 28: ROLE UPDATE RESPONSE CONTAINS AUDIT INFORMATION
# ============================================================


def test_role_update_returns_audit_information(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    owner = create_identity(db_session_factory)

    target = create_member(
        db_session_factory,
        owner["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        owner,
    )

    response = client.patch(
        (f"/api/v1/organizations/members/{target['membership_id']}/role"),
        headers=organization_headers(owner),
        json={
            "new_role": "viewer",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["acting_user_id"] == str(owner["user_id"])

    assert body["organization_id"] == str(owner["organization_id"])

    assert body["membership_id"] == str(target["membership_id"])

    assert body["previous_role"] == "editor"

    assert body["new_role"] == "viewer"

    modified_at = datetime.fromisoformat(body["modified_at"].replace("Z", "+00:00"))

    assert modified_at.tzinfo is not None


# ============================================================
# TEST 29: REMOVAL RESPONSE CONTAINS AUDIT INFORMATION
# ============================================================


def test_removal_returns_audit_information(
    membership_management_api,
):

    client = membership_management_api["client"]

    db_session_factory = membership_management_api["db_session_factory"]

    administrator = create_identity(
        db_session_factory,
        role=MembershipRole.ADMINISTRATOR,
    )

    target = create_member(
        db_session_factory,
        administrator["organization_id"],
    )

    authenticate_as(
        membership_management_api,
        administrator,
    )

    response = client.delete(
        (f"/api/v1/organizations/members/{target['membership_id']}"),
        headers=organization_headers(administrator),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["acting_user_id"] == str(administrator["user_id"])

    assert body["organization_id"] == str(administrator["organization_id"])

    assert body["membership_id"] == str(target["membership_id"])

    assert body["previous_role"] == "editor"

    assert body["previous_status"] == "active"

    assert body["new_status"] == "inactive"

    removed_at = datetime.fromisoformat(body["removed_at"].replace("Z", "+00:00"))

    assert removed_at.tzinfo is not None
