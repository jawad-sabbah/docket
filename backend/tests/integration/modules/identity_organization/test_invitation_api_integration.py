"""
DOC-26: Employee Invitation API Integration Tests.

Integration scope:

    HTTP Request
        -> FastAPI Invitation Router
        -> Authentication Dependency
        -> Organization Context Resolution (DOC-22)
        -> Authorization (DOC-23)
        -> Create / Resend / Revoke Use Cases
        -> SQLAlchemy Unit of Work
        -> SQLAlchemy Repositories
        -> SQLite Database

Testing strategy:
    - Use the real FastAPI application.
    - Use real SQLAlchemy repositories and Unit of Work.
    - Use real organization-context resolution.
    - Use real authorization service.
    - Use actual invitation application use cases.
    - Use an isolated in-memory SQLite database.
    - Replace authentication with a deterministic test identity.
    - Mock only external email delivery.

Security coverage:
    - Authentication.
    - Organization isolation.
    - Invitation permissions.
    - Role assignment permissions.
    - Active membership protection.
    - Duplicate invitation protection.
    - Token rotation.
    - Token invalidation after revocation.
    - Email delivery failure handling.
"""

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.main import app
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.application.use_cases.resend_invitation import (
    ResendInvitation,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.application.use_cases.revoke_invitation import (
    RevokeInvitation,
)
from app.modules.identity_organization.application.use_cases.send_invitation_email import (
    SendInvitationEmail,
)
from app.modules.identity_organization.application.use_cases.validate_invitation_token import (
    ValidateInvitationToken,
)
from app.modules.identity_organization.domain.exceptions import (
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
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
    get_create_invitation,
    get_current_user,
    get_resend_invitation,
    get_resolve_organization_context,
    get_revoke_invitation,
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

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    yield TestSessionLocal

    engine.dispose()


# ============================================================
# FAKE EMAIL SENDER
# ============================================================


class FakeEmailSender:
    def __init__(self):

        self.calls = []

        self.error = None

    def send_invitation_email(
        self,
        recipient,
        invitation_url,
        organization_name,
        assigned_role,
        expires_at,
    ):

        self.calls.append(
            {
                "recipient": recipient,
                "invitation_url": invitation_url,
                "organization_name": organization_name,
                "assigned_role": assigned_role,
                "expires_at": expires_at,
            }
        )

        if self.error is not None:
            raise self.error


# ============================================================
# TEST ENVIRONMENT
# ============================================================


@pytest.fixture
def invitation_api(
    db_session_factory,
):

    app.dependency_overrides.clear()

    email_sender = FakeEmailSender()

    token_manager = InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )

    auth_state = {
        "current_user": None,
    }

    acceptance_url = "https://docket.example.com/accept-invitation"

    def uow_factory():
        return SQLAlchemyUnitOfWork(session_factory=db_session_factory)

    permission_checker = CheckPermission(
        authorization_service=AuthorizationService(),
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
    # Real organization-context resolution
    # --------------------------------------------------------

    app.dependency_overrides[get_resolve_organization_context] = lambda: (
        ResolveOrganizationContext(
            unit_of_work_factory=uow_factory,
        )
    )

    # --------------------------------------------------------
    # Shared invitation email use case
    # --------------------------------------------------------

    send_invitation_email = SendInvitationEmail(
        email_sender=email_sender,
        token_manager=token_manager,
        invitation_acceptance_url=acceptance_url,
    )

    # --------------------------------------------------------
    # Real CreateInvitation use case
    # --------------------------------------------------------

    app.dependency_overrides[get_create_invitation] = lambda: CreateInvitation(
        unit_of_work_factory=uow_factory,
        token_manager=token_manager,
        send_invitation_email=send_invitation_email,
        permission_checker=permission_checker,
        invitation_lifetime=timedelta(days=7),
    )

    # --------------------------------------------------------
    # Real ResendInvitation use case
    # --------------------------------------------------------

    app.dependency_overrides[get_resend_invitation] = lambda: ResendInvitation(
        unit_of_work_factory=uow_factory,
        token_manager=token_manager,
        send_invitation_email=send_invitation_email,
        permission_checker=permission_checker,
        invitation_lifetime=timedelta(days=7),
    )

    # --------------------------------------------------------
    # Real RevokeInvitation use case
    # --------------------------------------------------------

    app.dependency_overrides[get_revoke_invitation] = lambda: RevokeInvitation(
        unit_of_work_factory=uow_factory,
        permission_checker=permission_checker,
    )

    with TestClient(app) as client:
        yield {
            "client": client,
            "db_session_factory": db_session_factory,
            "email_sender": email_sender,
            "token_manager": token_manager,
            "auth_state": auth_state,
            "uow_factory": uow_factory,
        }

    app.dependency_overrides.clear()


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_identity(
    db_session_factory,
    *,
    role=MembershipRole.OWNER,
    organization_name="ABC Restaurant",
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()

    organization_id = uuid4()

    membership_id = uuid4()

    email = f"{uuid4().hex}@example.com"

    with db_session_factory() as session:
        user = UserModel(
            id=user_id,
            full_name="Test Owner",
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
        "email": email,
    }


def create_organization_member(
    db_session_factory,
    organization_id,
    email,
    role=MembershipRole.VIEWER,
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()

    membership_id = uuid4()

    with db_session_factory() as session:
        user = UserModel(
            id=user_id,
            full_name="Invited Employee",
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
            status="active",
            created_at=now,
            updated_at=now,
        )

        session.add(membership)

        session.commit()

    return user_id


def authenticate_as(
    invitation_api,
    identity,
):

    invitation_api["auth_state"]["current_user"] = AuthenticateUserOutput(
        user_id=identity["user_id"],
        session_id=uuid4(),
        full_name="Test Owner",
        email=identity["email"],
    )


def organization_headers(identity):

    return {"X-Organization-ID": str(identity["organization_id"])}


def create_invitation_request(
    client,
    identity,
    email="sarah@example.com",
    role="editor",
):

    return client.post(
        "/api/v1/organizations/invitations",
        headers=organization_headers(identity),
        json={
            "invited_email": email,
            "assigned_role": role,
        },
    )


def get_invitation_record(
    db_session_factory,
    invitation_id,
):

    # API responses contain UUIDs as strings.
    # SQLAlchemy Uuid(as_uuid=True) expects UUID objects.
    if isinstance(invitation_id, str):
        invitation_id = UUID(invitation_id)

    with db_session_factory() as session:
        invitation = session.get(
            InvitationModel,
            invitation_id,
        )

        if invitation is None:
            return None

        return {
            "id": invitation.id,
            "organization_id": invitation.organization_id,
            "invited_email": invitation.invited_email,
            "assigned_role": invitation.assigned_role,
            "token_hash": invitation.token_hash,
            "status": invitation.status,
            "expires_at": invitation.expires_at,
            "revoked_at": invitation.revoked_at,
        }


def count_invitations(db_session_factory):

    with db_session_factory() as session:
        return session.scalar(select(func.count()).select_from(InvitationModel))


def extract_raw_token(email_call):

    query = parse_qs(urlsplit(email_call["invitation_url"]).query)

    return query["token"][0]


# ============================================================
# TEST 1: CREATE INVITATION END-TO-END
# ============================================================


def test_create_invitation_end_to_end(invitation_api):

    client = invitation_api["client"]

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    token_manager = invitation_api["token_manager"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    response = create_invitation_request(
        client,
        identity,
    )

    assert response.status_code == 201

    body = response.json()

    assert body["invited_email"] == "sarah@example.com"

    assert body["organization_id"] == str(identity["organization_id"])

    assert body["assigned_role"] == "editor"

    assert body["status"] == "pending"

    assert set(body.keys()) == {
        "id",
        "invited_email",
        "organization_id",
        "assigned_role",
        "status",
        "expires_at",
    }

    invitation = get_invitation_record(
        db_session_factory,
        body["id"],
    )

    assert invitation is not None

    assert invitation["status"] == "pending"

    assert invitation["token_hash"] is not None

    assert len(email_sender.calls) == 1

    email_call = email_sender.calls[0]

    assert email_call["recipient"].value == "sarah@example.com"

    assert email_call["organization_name"] == "ABC Restaurant"

    assert email_call["assigned_role"] == MembershipRole.EDITOR

    raw_token = extract_raw_token(email_call)

    assert token_manager.hash_token(raw_token) == (invitation["token_hash"])

    assert raw_token not in response.text

    assert invitation["token_hash"] not in response.text


# ============================================================
# TEST 2: AUTHENTICATION IS REQUIRED
# ============================================================


def test_create_invitation_requires_authentication(invitation_api):

    identity = create_identity(invitation_api["db_session_factory"])

    response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert response.status_code == 401

    assert count_invitations(invitation_api["db_session_factory"]) == 0


# ============================================================
# TEST 3: ORGANIZATION MEMBERSHIP IS REQUIRED
# ============================================================


def test_create_invitation_rejects_another_organization(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(
        invitation_api,
        organization_a,
    )

    response = create_invitation_request(
        invitation_api["client"],
        organization_b,
    )

    assert response.status_code == 403

    assert count_invitations(db_session_factory) == 0


# ============================================================
# TEST 4: ADMINISTRATOR CANNOT CREATE INVITATIONS
# ============================================================


def test_administrator_cannot_create_invitation(invitation_api):

    identity = create_identity(
        invitation_api["db_session_factory"],
        role=MembershipRole.ADMINISTRATOR,
    )

    authenticate_as(invitation_api, identity)

    response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert response.status_code == 403

    assert count_invitations(invitation_api["db_session_factory"]) == 0


# ============================================================
# TEST 5: INVALID EMAIL IS REJECTED
# ============================================================


def test_create_invitation_invalid_email(invitation_api):

    identity = create_identity(invitation_api["db_session_factory"])

    authenticate_as(invitation_api, identity)

    response = create_invitation_request(
        invitation_api["client"],
        identity,
        email="invalid-email",
    )

    assert response.status_code == 422

    assert count_invitations(invitation_api["db_session_factory"]) == 0


# ============================================================
# TEST 6: UNSUPPORTED ROLE IS REJECTED
# ============================================================


def test_create_invitation_invalid_role(invitation_api):

    identity = create_identity(invitation_api["db_session_factory"])

    authenticate_as(invitation_api, identity)

    response = create_invitation_request(
        invitation_api["client"],
        identity,
        role="super_admin",
    )

    assert response.status_code == 422

    assert count_invitations(invitation_api["db_session_factory"]) == 0


# ============================================================
# TEST 7: EXISTING ACTIVE MEMBER CANNOT BE INVITED
# ============================================================


def test_create_invitation_rejects_active_member(invitation_api):

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    invited_email = "existing.member@example.com"

    create_organization_member(
        db_session_factory,
        identity["organization_id"],
        invited_email,
    )

    authenticate_as(invitation_api, identity)

    response = create_invitation_request(
        invitation_api["client"],
        identity,
        email=invited_email,
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS")

    assert count_invitations(db_session_factory) == 0


# ============================================================
# TEST 8: DUPLICATE PENDING INVITATION IS REJECTED
# ============================================================


def test_create_invitation_rejects_duplicate_pending(invitation_api):

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    first_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert first_response.status_code == 201

    second_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert second_response.status_code == 409

    assert second_response.json()["error"]["code"] == (
        "PENDING_INVITATION_ALREADY_EXISTS"
    )

    assert count_invitations(db_session_factory) == 1


# ============================================================
# TEST 9: EMAIL FAILURE PRESERVES CREATED INVITATION
# ============================================================


def test_create_invitation_email_failure_preserves_record(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    email_sender.error = EmailDeliveryError("Resend unavailable.")

    response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert response.status_code == 503

    body = response.json()

    assert body["error"]["code"] == ("INVITATION_EMAIL_DELIVERY_FAILED")

    invitation_id = body["error"]["invitation_id"]

    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted is not None

    assert persisted["status"] == "pending"

    assert count_invitations(db_session_factory) == 1


# ============================================================
# TEST 10: RESEND ROTATES TOKEN WITHOUT CREATING A NEW RECORD
# ============================================================


def test_resend_invitation_rotates_token(invitation_api):

    client = invitation_api["client"]

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    token_manager = invitation_api["token_manager"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        client,
        identity,
    )

    invitation_id = create_response.json()["id"]

    initial_record = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    old_token = extract_raw_token(email_sender.calls[0])

    old_hash = initial_record["token_hash"]

    response = client.post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    assert response.json()["id"] == invitation_id

    assert response.json()["status"] == "pending"

    updated_record = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    new_token = extract_raw_token(email_sender.calls[1])

    assert updated_record["token_hash"] != old_hash

    assert token_manager.hash_token(new_token) == (updated_record["token_hash"])

    assert token_manager.hash_token(old_token) != (updated_record["token_hash"])

    assert count_invitations(db_session_factory) == 1

    assert len(email_sender.calls) == 2

    assert updated_record["assigned_role"] == "editor"


# ============================================================
# TEST 11: ADMINISTRATOR CANNOT RESEND INVITATIONS
# ============================================================


def test_administrator_cannot_resend_invitation(invitation_api):

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    invitation_id = create_response.json()["id"]

    admin_user_id = create_organization_member(
        db_session_factory,
        identity["organization_id"],
        "admin@example.com",
        role=MembershipRole.ADMINISTRATOR,
    )

    admin_identity = {
        "user_id": admin_user_id,
        "organization_id": identity["organization_id"],
        "email": "admin@example.com",
    }

    authenticate_as(invitation_api, admin_identity)

    response = invitation_api["client"].post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers=organization_headers(admin_identity),
    )

    assert response.status_code == 403


# ============================================================
# TEST 12: RESEND CANNOT ACCESS ANOTHER ORGANIZATION
# ============================================================


def test_resend_invitation_cross_organization_is_rejected(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(invitation_api, organization_b)

    create_response = create_invitation_request(
        invitation_api["client"],
        organization_b,
    )

    invitation_id = create_response.json()["id"]

    authenticate_as(invitation_api, organization_a)

    response = invitation_api["client"].post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 404

    assert response.json()["error"]["code"] == ("INVITATION_NOT_FOUND")


# ============================================================
# TEST 13: RESEND EMAIL FAILURE PRESERVES TOKEN ROTATION
# ============================================================


def test_resend_email_failure_preserves_rotated_token(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    invitation_id = create_response.json()["id"]

    initial_record = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    old_hash = initial_record["token_hash"]

    email_sender.error = EmailDeliveryError("Resend unavailable.")

    response = invitation_api["client"].post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers=organization_headers(identity),
    )

    assert response.status_code == 503

    body = response.json()

    assert body["error"]["invitation_id"] == invitation_id

    updated_record = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert updated_record["token_hash"] != old_hash

    assert updated_record["status"] == "pending"

    assert count_invitations(db_session_factory) == 1


# ============================================================
# TEST 14: REVOKE INVITATION END-TO-END
# ============================================================


def test_revoke_invitation_end_to_end(invitation_api):

    client = invitation_api["client"]

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        client,
        identity,
    )

    invitation_id = create_response.json()["id"]

    raw_token = extract_raw_token(email_sender.calls[0])

    response = client.delete(
        f"/api/v1/organizations/invitations/{invitation_id}",
        headers=organization_headers(identity),
    )

    assert response.status_code == 200

    assert response.json()["id"] == invitation_id

    assert response.json()["status"] == "revoked"

    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted["status"] == "revoked"

    assert persisted["revoked_at"] is not None

    # The original token must no longer validate.
    validator = ValidateInvitationToken(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        token_manager=invitation_api["token_manager"],
    )

    with pytest.raises(InvitationNotPendingError):
        validator.execute(
            raw_token=raw_token,
            now=datetime.now(timezone.utc),
        )


# ============================================================
# TEST 15: ADMINISTRATOR CANNOT REVOKE INVITATIONS
# ============================================================


def test_administrator_cannot_revoke_invitation(invitation_api):

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    invitation_id = create_response.json()["id"]

    admin_user_id = create_organization_member(
        db_session_factory,
        identity["organization_id"],
        "admin@example.com",
        role=MembershipRole.ADMINISTRATOR,
    )

    admin_identity = {
        "user_id": admin_user_id,
        "organization_id": identity["organization_id"],
        "email": "admin@example.com",
    }

    authenticate_as(invitation_api, admin_identity)

    response = invitation_api["client"].delete(
        f"/api/v1/organizations/invitations/{invitation_id}",
        headers=organization_headers(admin_identity),
    )

    assert response.status_code == 403

    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted["status"] == "pending"


# ============================================================
# TEST 16: REVOKE CANNOT ACCESS ANOTHER ORGANIZATION
# ============================================================


def test_revoke_invitation_cross_organization_is_rejected(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    authenticate_as(invitation_api, organization_b)

    create_response = create_invitation_request(
        invitation_api["client"],
        organization_b,
    )

    invitation_id = create_response.json()["id"]

    authenticate_as(invitation_api, organization_a)

    response = invitation_api["client"].delete(
        f"/api/v1/organizations/invitations/{invitation_id}",
        headers=organization_headers(organization_a),
    )

    assert response.status_code == 404

    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted["status"] == "pending"


# ============================================================
# TEST 17: RESEND AND REVOKE REJECT INVALID UUID
# ============================================================


@pytest.mark.parametrize(
    "method",
    [
        "post",
        "delete",
    ],
)
def test_invitation_operations_reject_invalid_uuid(
    invitation_api,
    method,
):

    identity = create_identity(invitation_api["db_session_factory"])

    authenticate_as(invitation_api, identity)

    url = "/api/v1/organizations/invitations/invalid-uuid"

    if method == "post":
        url += "/resend"

        response = invitation_api["client"].post(
            url,
            headers=organization_headers(identity),
        )

    else:
        response = invitation_api["client"].delete(
            url,
            headers=organization_headers(identity),
        )

    assert response.status_code == 422


# ============================================================
# TEST 18: USER ACTIVE IN ANOTHER ORGANIZATION CAN BE INVITED
# ============================================================


def test_user_from_another_organization_can_be_invited(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    invited_email = "member.other.organization@example.com"

    # The invited user already belongs to organization B.
    create_organization_member(
        db_session_factory,
        organization_b["organization_id"],
        invited_email,
    )

    # Owner of organization A invites the same user.
    authenticate_as(invitation_api, organization_a)

    response = create_invitation_request(
        invitation_api["client"],
        organization_a,
        email=invited_email,
    )

    assert response.status_code == 201

    assert response.json()["organization_id"] == str(organization_a["organization_id"])


# ============================================================
# TEST 19: FAILED EMAIL DOES NOT ALLOW DUPLICATE CREATION
# ============================================================


def test_email_failure_does_not_allow_duplicate_invitation(
    invitation_api,
):

    db_session_factory = invitation_api["db_session_factory"]

    email_sender = invitation_api["email_sender"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    email_sender.error = EmailDeliveryError("Resend unavailable.")

    first_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert first_response.status_code == 503

    assert count_invitations(db_session_factory) == 1

    # The first invitation was committed despite the email failure.
    # Creating another invitation for the same email must be rejected.
    second_response = create_invitation_request(
        invitation_api["client"],
        identity,
    )

    assert second_response.status_code == 409

    assert second_response.json()["error"]["code"] == (
        "PENDING_INVITATION_ALREADY_EXISTS"
    )

    assert count_invitations(db_session_factory) == 1


# ============================================================
# TEST 20: REVOKED INVITATION CANNOT BE RESENT
# ============================================================


def test_resend_revoked_invitation_returns_conflict(
    invitation_api,
):

    client = invitation_api["client"]

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        client,
        identity,
    )

    invitation_id = create_response.json()["id"]

    # Revoke the invitation first.
    revoke_response = client.delete(
        f"/api/v1/organizations/invitations/{invitation_id}",
        headers=organization_headers(identity),
    )

    assert revoke_response.status_code == 200

    # Attempt to resend the revoked invitation.
    resend_response = client.post(
        f"/api/v1/organizations/invitations/{invitation_id}/resend",
        headers=organization_headers(identity),
    )

    assert resend_response.status_code == 409

    assert resend_response.json()["error"]["code"] == ("INVITATION_NOT_PENDING")

    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted["status"] == "revoked"


# ============================================================
# TEST 21: EXPIRED INVITATION CANNOT BE REVOKED
# ============================================================


def test_revoke_expired_invitation_marks_it_expired(
    invitation_api,
):

    client = invitation_api["client"]

    db_session_factory = invitation_api["db_session_factory"]

    identity = create_identity(db_session_factory)

    authenticate_as(invitation_api, identity)

    create_response = create_invitation_request(
        client,
        identity,
    )

    invitation_id = create_response.json()["id"]

    # Simulate an invitation that was created in the past
    # and expired one day ago. Preserve the domain invariant:
    # expires_at must be later than created_at.
    with db_session_factory() as session:
        invitation = session.get(
            InvitationModel,
            UUID(invitation_id),
        )

        assert invitation is not None

        expired_at = datetime.now(timezone.utc) - timedelta(days=1)

        invitation.created_at = expired_at - timedelta(days=7)
        invitation.expires_at = expired_at
        invitation.updated_at = datetime.now(timezone.utc)

        session.commit()
        session.refresh(invitation)

        # Confirm SQLite persisted a valid, already-expired record.
        assert invitation.created_at < invitation.expires_at

        assert invitation.expires_at < (datetime.now(timezone.utc).replace(tzinfo=None))

    # Confirm the repository maps SQLite timestamps back to
    # timezone-aware UTC before the API use case receives them.
    with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
        loaded_invitation = uow.invitations.get_by_id_for_organization_for_update(
            invitation_id=UUID(invitation_id),
            organization_id=identity["organization_id"],
        )

        assert loaded_invitation is not None

        assert loaded_invitation.status.value == "pending"

        assert loaded_invitation.expires_at.tzinfo is not None

        assert loaded_invitation.expires_at.utcoffset() == timedelta(0)

        assert loaded_invitation.expires_at < datetime.now(timezone.utc)

    response = client.delete(
        f"/api/v1/organizations/invitations/{invitation_id}",
        headers=organization_headers(identity),
    )

    assert response.status_code == 409

    assert response.json()["error"]["code"] == ("INVITATION_EXPIRED")

    # The expired status must be persisted.
    persisted = get_invitation_record(
        db_session_factory,
        invitation_id,
    )

    assert persisted["status"] == "expired"
