"""
DOC-27: Invitation Acceptance Integration and Security Tests.

Integration scope:

    HTTP Request
        -> FastAPI Invitation Acceptance Router
        -> Authenticated User
        -> AcceptInvitation Use Case
        -> Invitation Token Manager
        -> SQLAlchemy Unit of Work
        -> Invitation / User / Organization / Membership Repositories
        -> SQLite Database

Testing strategy:
    - Real FastAPI application.
    - Real SQLAlchemy repositories.
    - Real Unit of Work.
    - Real invitation token hashing.
    - Real invitation acceptance use case.
    - Real membership creation and reactivation.
    - SQLite with foreign-key enforcement.
    - Authentication identity overridden for deterministic tests.
    - No external email delivery.

Note:
    SQLite does not enforce SELECT FOR UPDATE.
    PostgreSQL concurrency guarantees require separate
    PostgreSQL-backed integration tests.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.accept_invitation import (
    AcceptInvitation,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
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
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_accept_invitation,
    get_current_user,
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
# TOKEN MANAGER FIXTURE
# ============================================================


@pytest.fixture
def token_manager():

    return InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )


# ============================================================
# ACCEPTANCE API FIXTURE
# ============================================================


@pytest.fixture
def acceptance_api(
    db_session_factory,
    token_manager,
):

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides.clear()

    auth_state = {
        "current_user": None,
    }

    def unit_of_work_factory():

        return SQLAlchemyUnitOfWork(
            session_factory=db_session_factory,
        )

    accept_invitation_use_case = AcceptInvitation(
        unit_of_work_factory=unit_of_work_factory,
        token_manager=token_manager,
    )

    # --------------------------------------------------------
    # Authentication override
    # --------------------------------------------------------

    def override_current_user():

        current_user = auth_state["current_user"]

        if current_user is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        return current_user

    app.dependency_overrides[get_current_user] = override_current_user

    # --------------------------------------------------------
    # Real acceptance use case
    # --------------------------------------------------------

    def override_accept_invitation():

        return accept_invitation_use_case

    app.dependency_overrides[get_accept_invitation] = override_accept_invitation

    try:
        with TestClient(
            app,
            raise_server_exceptions=False,
        ) as client:
            yield {
                "client": client,
                "db_session_factory": db_session_factory,
                "token_manager": token_manager,
                "auth_state": auth_state,
                "use_case": accept_invitation_use_case,
            }

    finally:
        app.dependency_overrides.clear()

        app.dependency_overrides.update(original_overrides)


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_acceptance_scenario(
    db_session_factory,
    token_manager,
    *,
    invited_email="sarah@example.com",
    user_email=None,
    email_verified=True,
    user_active=True,
    organization_status="active",
    invitation_status=InvitationStatus.PENDING,
    assigned_role=MembershipRole.EDITOR,
    existing_membership_status=None,
):

    now = datetime.now(timezone.utc)

    invited_user_email = user_email or invited_email

    inviter_user_id = uuid4()

    invited_user_id = uuid4()

    organization_id = uuid4()

    inviter_membership_id = uuid4()

    existing_membership_id = uuid4() if existing_membership_status is not None else None

    # --------------------------------------------------------
    # Create users, organization and memberships
    # --------------------------------------------------------

    with db_session_factory() as session:
        inviter = UserModel(
            id=inviter_user_id,
            full_name="Organization Owner",
            email=f"{uuid4().hex}@example.com",
            password_hash="test-password-hash",
            is_active=True,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )

        invited_user = UserModel(
            id=invited_user_id,
            full_name="Sarah Haddad",
            email=invited_user_email,
            password_hash="test-password-hash",
            is_active=user_active,
            email_verified_at=(now if email_verified else None),
            created_at=now,
            updated_at=now,
        )

        organization = OrganizationModel(
            id=organization_id,
            name="ABC Restaurant",
            slug=f"org-{uuid4().hex[:12]}",
            status=organization_status,
            created_at=now,
            updated_at=now,
        )

        session.add(inviter)

        session.add(invited_user)

        session.add(organization)

        session.flush()

        inviter_membership = MembershipModel(
            id=inviter_membership_id,
            user_id=inviter_user_id,
            organization_id=organization_id,
            role=MembershipRole.OWNER.value,
            status="active",
            created_at=now,
            updated_at=now,
        )

        session.add(inviter_membership)

        if existing_membership_status is not None:
            existing_membership = MembershipModel(
                id=existing_membership_id,
                user_id=invited_user_id,
                organization_id=organization_id,
                role=MembershipRole.VIEWER.value,
                status=existing_membership_status,
                created_at=now - timedelta(days=30),
                updated_at=now - timedelta(days=1),
            )

            session.add(existing_membership)

        session.commit()

    # --------------------------------------------------------
    # Create invitation
    # --------------------------------------------------------

    generated_token = token_manager.generate()

    if invitation_status == InvitationStatus.EXPIRED:
        created_at = now - timedelta(days=8)

        expires_at = now - timedelta(days=1)

    else:
        created_at = now - timedelta(days=1)

        expires_at = now + timedelta(days=6)

    invitation = Invitation(
        id=uuid4(),
        organization_id=organization_id,
        invited_email=EmailAddress(invited_email),
        invited_by_membership_id=inviter_membership_id,
        assigned_role=assigned_role,
        token_hash=generated_token.token_hash,
        status=invitation_status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
        accepted_at=(now if invitation_status == InvitationStatus.ACCEPTED else None),
        revoked_at=(now if invitation_status == InvitationStatus.REVOKED else None),
    )

    with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
        uow.invitations.add(invitation)

        uow.commit()

    return {
        "invitation_id": invitation.id,
        "raw_token": generated_token.raw_token,
        "token_hash": generated_token.token_hash,
        "user_id": invited_user_id,
        "invited_email": invited_email,
        "organization_id": organization_id,
        "inviter_membership_id": inviter_membership_id,
        "existing_membership_id": existing_membership_id,
    }


def authenticate_as(
    acceptance_api,
    scenario,
):

    acceptance_api["auth_state"]["current_user"] = AuthenticateUserOutput(
        user_id=scenario["user_id"],
        session_id=uuid4(),
        full_name="Sarah Haddad",
        email=scenario["invited_email"],
    )


def get_invitation_record(
    db_session_factory,
    invitation_id,
):

    with db_session_factory() as session:
        invitation = session.get(
            InvitationModel,
            invitation_id,
        )

        return invitation


def get_membership_record(
    db_session_factory,
    user_id,
    organization_id,
):

    with db_session_factory() as session:
        statement = select(MembershipModel).where(
            MembershipModel.user_id == user_id,
            MembershipModel.organization_id == organization_id,
        )

        return session.scalar(statement)


def count_memberships(
    db_session_factory,
    user_id,
    organization_id,
):

    with db_session_factory() as session:
        statement = select(MembershipModel).where(
            MembershipModel.user_id == user_id,
            MembershipModel.organization_id == organization_id,
        )

        return len(session.scalars(statement).all())


def accept_request(
    client,
    raw_token,
):

    return client.post(
        "/api/v1/invitations/accept",
        json={
            "token": raw_token,
        },
    )


# ============================================================
# TEST 1: SUCCESSFUL INVITATION ACCEPTANCE
# ============================================================


def test_accept_invitation_end_to_end(
    acceptance_api,
):

    client = acceptance_api["client"]

    db_session_factory = acceptance_api["db_session_factory"]

    token_manager = acceptance_api["token_manager"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        token_manager,
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    # No organization header is provided.
    response = accept_request(
        client,
        scenario["raw_token"],
    )

    assert response.status_code == 200

    body = response.json()

    assert body["organization_id"] == str(scenario["organization_id"])

    assert body["role"] == "editor"

    assert body["status"] == "active"

    assert body["membership_id"] is not None

    assert body["accepted_at"] is not None

    # Invitation must be accepted.
    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.ACCEPTED.value

    assert invitation.accepted_at is not None

    # Membership must be created.
    membership = get_membership_record(
        db_session_factory,
        scenario["user_id"],
        scenario["organization_id"],
    )

    assert membership is not None

    assert str(membership.id) == body["membership_id"]

    assert membership.role == MembershipRole.EDITOR.value

    assert membership.status == "active"

    # Only one membership exists.
    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 1
    )

    # Raw token is never returned.
    assert scenario["raw_token"] not in response.text

    assert scenario["token_hash"] not in response.text

    assert "token_hash" not in body

    assert "raw_token" not in body


# ============================================================
# TEST 2: AUTHENTICATION IS REQUIRED
# ============================================================


def test_accept_invitation_requires_authentication(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 401

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 3: INVALID TOKEN IS REJECTED
# ============================================================


def test_accept_invitation_invalid_token(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        "invalid-invitation-token",
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == ("INVALID_INVITATION_TOKEN")

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value


# ============================================================
# TEST 4: EMAIL MISMATCH IS REJECTED
# ============================================================


def test_accept_invitation_email_mismatch(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        invited_email="sarah@example.com",
        user_email="another@example.com",
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("INVITATION_EMAIL_MISMATCH")

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 5: EMAIL NORMALIZATION IS RESPECTED
# ============================================================


def test_accept_invitation_normalizes_email(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        invited_email="sarah@example.com",
        user_email=" Sarah@Example.COM ",
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 200

    assert response.json()["role"] == "editor"


# ============================================================
# TEST 6: UNVERIFIED EMAIL CANNOT ACCEPT
# ============================================================


def test_accept_invitation_unverified_email(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        email_verified=False,
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("EMAIL_NOT_VERIFIED")

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value


# ============================================================
# TEST 7: INACTIVE USER CANNOT ACCEPT
# ============================================================


def test_accept_invitation_inactive_user(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        user_active=False,
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 403

    assert response.json()["error"]["code"] == ("INACTIVE_USER")

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 8: EXPIRED INVITATION IS PERSISTED AS EXPIRED
# ============================================================


def test_accept_expired_invitation(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        invitation_status=InvitationStatus.PENDING,
    )

    # Set a valid historical expiration period.
    with db_session_factory() as session:
        invitation = session.get(
            InvitationModel,
            scenario["invitation_id"],
        )

        expired_at = datetime.now(timezone.utc) - timedelta(days=1)

        invitation.created_at = expired_at - timedelta(days=7)

        invitation.expires_at = expired_at

        invitation.updated_at = datetime.now(timezone.utc)

        session.commit()

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_EXPIRED")

    persisted = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert persisted.status == InvitationStatus.EXPIRED.value

    assert persisted.expired_at is not None

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 9: REVOKED INVITATION CANNOT BE ACCEPTED
# ============================================================


def test_accept_revoked_invitation(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        invitation_status=InvitationStatus.REVOKED,
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_NOT_PENDING")

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 10: ACCEPTED INVITATION CANNOT BE REUSED
# ============================================================


def test_accept_previously_accepted_invitation(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        invitation_status=InvitationStatus.ACCEPTED,
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_NOT_PENDING")

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )


# ============================================================
# TEST 11: EXISTING ACTIVE MEMBERSHIP IS REJECTED
# ============================================================


def test_accept_invitation_existing_active_membership(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        existing_membership_status="active",
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS")

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value

    membership = get_membership_record(
        db_session_factory,
        scenario["user_id"],
        scenario["organization_id"],
    )

    assert membership.status == "active"

    assert membership.role == MembershipRole.VIEWER.value

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 1
    )


# ============================================================
# TEST 12: INACTIVE MEMBERSHIP IS REACTIVATED
# ============================================================


def test_accept_invitation_reactivates_membership(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        existing_membership_status="inactive",
    )

    original_membership_id = scenario["existing_membership_id"]

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 200

    body = response.json()

    assert body["membership_id"] == str(original_membership_id)

    assert body["role"] == "editor"

    assert body["status"] == "active"

    membership = get_membership_record(
        db_session_factory,
        scenario["user_id"],
        scenario["organization_id"],
    )

    assert membership.id == original_membership_id

    assert membership.status == "active"

    assert membership.role == MembershipRole.EDITOR.value

    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 1
    )


# ============================================================
# TEST 13: INACTIVE ORGANIZATION CANNOT ACCEPT INVITATION
# ============================================================


def test_accept_invitation_inactive_organization(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
        organization_status="inactive",
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = accept_request(
        acceptance_api["client"],
        scenario["raw_token"],
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_ORGANIZATION_UNAVAILABLE")

    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value


# ============================================================
# TEST 14: CLIENT CANNOT CHANGE ORGANIZATION OR ROLE
# ============================================================


def test_accept_invitation_rejects_client_supplied_role_and_organization(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    response = acceptance_api["client"].post(
        "/api/v1/invitations/accept",
        json={
            "token": scenario["raw_token"],
            "organization_id": str(uuid4()),
            "role": "owner",
        },
    )

    assert response.status_code == 422

    assert (
        get_invitation_record(
            db_session_factory,
            scenario["invitation_id"],
        ).status
        == InvitationStatus.PENDING.value
    )


# ============================================================
# TEST 15: DATABASE FAILURE ROLLS BACK BOTH OPERATIONS
# ============================================================


def test_accept_invitation_transaction_rolls_back(
    acceptance_api,
):

    db_session_factory = acceptance_api["db_session_factory"]

    scenario = create_acceptance_scenario(
        db_session_factory,
        acceptance_api["token_manager"],
    )

    authenticate_as(
        acceptance_api,
        scenario,
    )

    def fail_before_commit(session):

        raise RuntimeError("Simulated transaction commit failure.")

    session_class = db_session_factory.class_

    event.listen(
        session_class,
        "before_commit",
        fail_before_commit,
    )

    try:
        response = accept_request(
            acceptance_api["client"],
            scenario["raw_token"],
        )

    finally:
        event.remove(
            session_class,
            "before_commit",
            fail_before_commit,
        )

    assert response.status_code == 500

    # Invitation must remain pending.
    invitation = get_invitation_record(
        db_session_factory,
        scenario["invitation_id"],
    )

    assert invitation.status == InvitationStatus.PENDING.value

    assert invitation.accepted_at is None

    # Membership must not have been committed.
    assert (
        count_memberships(
            db_session_factory,
            scenario["user_id"],
            scenario["organization_id"],
        )
        == 0
    )
