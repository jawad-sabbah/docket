"""
DOC-25: Invitation Infrastructure Integration Tests.

Purpose:
    Verify invitation persistence, token validation, lifecycle
    operations, organization isolation, database constraints,
    and email delivery failure behavior.

Integration scope:
    Application Use Cases
        -> SQLAlchemyUnitOfWork
        -> SQLAlchemyInvitationRepository
        -> SQLAlchemy database models

Testing strategy:
    - Use real SQLAlchemy repositories.
    - Use the actual Unit of Work.
    - Use actual invitation lifecycle use cases.
    - Use an isolated in-memory SQLite database.
    - Explicitly enable SQLite foreign-key enforcement.
    - Mock only external email delivery.
    - Never send real emails during automated tests.

Note:
    SQLite ignores SELECT FOR UPDATE. These tests verify repository
    behavior and database integrity, not PostgreSQL row-lock
    concurrency guarantees.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.expire_invitation import (
    ExpireInvitation,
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
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotFoundError,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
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
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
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
# TOKEN MANAGER FIXTURE
# ============================================================


@pytest.fixture
def token_manager():

    return InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )


# ============================================================
# TIME HELPER
# ============================================================


def utc_now():
    return datetime.now(timezone.utc)


# ============================================================
# FAKE EMAIL SENDER
# ============================================================


class FakeEmailSender:
    def __init__(self, error=None):

        self.error = error
        self.calls = []

    def send_invitation_email(self, **kwargs):

        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error


# ============================================================
# DATABASE HELPERS
# ============================================================


def create_identity(
    db_session_factory,
    organization_name="ABC Restaurant",
):

    now = datetime.now(timezone.utc)

    user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()

    with db_session_factory() as session:
        user = UserModel(
            id=user_id,
            full_name="Ahmad Owner",
            email=f"{uuid4().hex}@example.com",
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

        # Save parent records first.
        session.add(user)
        session.add(organization)

        session.flush()

        # Create membership after its referenced
        # user and organization exist.
        membership = MembershipModel(
            id=membership_id,
            user_id=user_id,
            organization_id=organization_id,
            role=MembershipRole.OWNER.value,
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
    }


def create_persisted_invitation(
    db_session_factory,
    token_manager,
    *,
    identity=None,
    expires_at=None,
    created_at=None,
    token_hash=None,
):

    identity = identity or create_identity(db_session_factory)

    now = datetime.now(timezone.utc)

    created_at = created_at or now

    expires_at = expires_at or (created_at + timedelta(days=7))

    generated_token = token_manager.generate()

    invitation = Invitation(
        id=uuid4(),
        organization_id=identity["organization_id"],
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=identity["membership_id"],
        assigned_role=MembershipRole.EDITOR,
        token_hash=token_hash or generated_token.token_hash,
        status=InvitationStatus.PENDING,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )

    with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
        uow.invitations.add(invitation)

        uow.commit()

    return invitation, generated_token.raw_token


def get_persisted_invitation(
    db_session_factory,
    invitation_id,
):

    with SQLAlchemyUnitOfWork(session_factory=db_session_factory) as uow:
        return uow.invitations.get_by_id(invitation_id)


def create_context(identity):

    return OrganizationContext(
        user_id=identity["user_id"],
        organization_id=identity["organization_id"],
        membership_id=identity["membership_id"],
        role=MembershipRole.OWNER,
    )


# ============================================================
# TEST 1: VALID INVITATION TOKEN THROUGH REAL REPOSITORY
# ============================================================


def test_validate_invitation_token_integration(
    db_session_factory,
    token_manager,
):

    invitation, raw_token = create_persisted_invitation(
        db_session_factory,
        token_manager,
    )

    use_case = ValidateInvitationToken(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        token_manager=token_manager,
    )

    result = use_case.execute(
        raw_token=raw_token,
        now=utc_now(),
    )

    assert result.id == invitation.id

    assert result.status == InvitationStatus.PENDING

    assert result.token_hash == invitation.token_hash


# ============================================================
# TEST 2: INVALID TOKEN IS REJECTED
# ============================================================


def test_invalid_invitation_token_integration(
    db_session_factory,
    token_manager,
):

    create_persisted_invitation(
        db_session_factory,
        token_manager,
    )

    use_case = ValidateInvitationToken(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        token_manager=token_manager,
    )

    with pytest.raises(InvalidInvitationTokenError):
        use_case.execute(
            raw_token="invalid-token",
            now=utc_now(),
        )


# ============================================================
# TEST 3: EXPIRED INVITATION IS PERSISTED
# ============================================================


def test_expired_invitation_is_persisted(
    db_session_factory,
    token_manager,
):

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation, raw_token = create_persisted_invitation(
        db_session_factory,
        token_manager,
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case = ValidateInvitationToken(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        token_manager=token_manager,
    )

    with pytest.raises(InvitationExpiredError):
        use_case.execute(raw_token=raw_token, now=now)

    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )

    assert persisted.status == InvitationStatus.EXPIRED

    assert persisted.expired_at is not None


# ============================================================
# TEST 4: REVOKE INVITATION WITHIN ORGANIZATION
# ============================================================


def test_revoke_invitation_integration(
    db_session_factory,
    token_manager,
):

    identity = create_identity(db_session_factory)

    invitation, _ = create_persisted_invitation(
        db_session_factory,
        token_manager,
        identity=identity,
    )

    use_case = RevokeInvitation(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        permission_checker=CheckPermission(
            authorization_service=AuthorizationService(),
        ),
    )

    result = use_case.execute(
        invitation_id=invitation.id,
        context=create_context(identity),
        now=datetime.now(timezone.utc),
    )

    assert result.status == InvitationStatus.REVOKED

    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )
    assert persisted.expires_at.tzinfo is not None

    assert persisted.expires_at.utcoffset() == timedelta(0)

    assert persisted.revoked_at.tzinfo is not None

    assert persisted.revoked_at.utcoffset() == timedelta(0)

    assert persisted.status == InvitationStatus.REVOKED

    assert persisted.revoked_at is not None


# ============================================================
# TEST 5: CROSS-ORGANIZATION REVOCATION IS REJECTED
# ============================================================


def test_cross_organization_revocation_is_rejected(
    db_session_factory,
    token_manager,
):

    organization_a = create_identity(
        db_session_factory,
        "ABC Restaurant",
    )

    organization_b = create_identity(
        db_session_factory,
        "XYZ Construction",
    )

    invitation, _ = create_persisted_invitation(
        db_session_factory,
        token_manager,
        identity=organization_b,
    )

    use_case = RevokeInvitation(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
        permission_checker=CheckPermission(
            authorization_service=AuthorizationService(),
        ),
    )

    with pytest.raises(InvitationNotFoundError):
        use_case.execute(
            invitation_id=invitation.id,
            context=create_context(organization_a),
            now=datetime.now(timezone.utc),
        )

    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )

    assert persisted.status == InvitationStatus.PENDING


# ============================================================
# TEST 6: EXPIRE INVITATION THROUGH REAL REPOSITORY
# ============================================================


def test_expire_invitation_integration(
    db_session_factory,
    token_manager,
):

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    identity = create_identity(db_session_factory)

    invitation, _ = create_persisted_invitation(
        db_session_factory,
        token_manager,
        identity=identity,
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case = ExpireInvitation(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
    )

    result = use_case.execute(
        invitation_id=invitation.id,
        organization_id=identity["organization_id"],
        now=now,
    )

    assert result.status == InvitationStatus.EXPIRED

    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )

    assert persisted.status == InvitationStatus.EXPIRED


# ============================================================
# TEST 7: EXPIRATION IS IDEMPOTENT
# ============================================================


def test_expire_invitation_is_idempotent(
    db_session_factory,
    token_manager,
):

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    identity = create_identity(db_session_factory)

    invitation, _ = create_persisted_invitation(
        db_session_factory,
        token_manager,
        identity=identity,
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )

    use_case = ExpireInvitation(
        unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
            session_factory=db_session_factory
        ),
    )

    first_result = use_case.execute(
        invitation_id=invitation.id,
        organization_id=identity["organization_id"],
        now=now,
    )

    original_expired_at = first_result.expired_at

    second_result = use_case.execute(
        invitation_id=invitation.id,
        organization_id=identity["organization_id"],
        now=now + timedelta(hours=1),
    )

    assert second_result.status == InvitationStatus.EXPIRED

    assert second_result.expired_at == original_expired_at


# ============================================================
# TEST 8: COMPOSITE FOREIGN KEY PREVENTS CROSS-ORGANIZATION INVITER
# ============================================================


def test_invitation_rejects_inviter_from_another_organization(
    db_session_factory,
):

    organization_a = create_identity(db_session_factory)

    organization_b = create_identity(db_session_factory)

    now = datetime.now(timezone.utc)

    invitation = InvitationModel(
        id=uuid4(),
        organization_id=organization_a["organization_id"],
        invited_email="sarah@example.com",
        invited_by_membership_id=organization_b["membership_id"],
        assigned_role=MembershipRole.EDITOR.value,
        token_hash="a" * 64,
        status=InvitationStatus.PENDING.value,
        expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )

    with db_session_factory() as session:
        session.add(invitation)

        with pytest.raises(IntegrityError):
            session.flush()

        session.rollback()


# ============================================================
# TEST 9: TOKEN HASH MUST BE UNIQUE
# ============================================================


def test_duplicate_invitation_token_hash_is_rejected(
    db_session_factory,
    token_manager,
):

    invitation, _ = create_persisted_invitation(
        db_session_factory,
        token_manager,
        token_hash="d" * 64,
    )

    duplicate = InvitationModel(
        id=uuid4(),
        organization_id=invitation.organization_id,
        invited_email="another@example.com",
        invited_by_membership_id=invitation.invited_by_membership_id,
        assigned_role=MembershipRole.VIEWER.value,
        token_hash=invitation.token_hash,
        status=InvitationStatus.PENDING.value,
        expires_at=invitation.expires_at,
        created_at=invitation.created_at,
        updated_at=invitation.updated_at,
    )

    with db_session_factory() as session:
        session.add(duplicate)

        with pytest.raises(IntegrityError):
            session.flush()

        session.rollback()


# ============================================================
# TEST 10: EMAIL FAILURE DOES NOT ROLLBACK COMMITTED INVITATION
# ============================================================


def test_email_failure_preserves_committed_invitation(
    db_session_factory,
    token_manager,
):

    invitation, raw_token = create_persisted_invitation(
        db_session_factory,
        token_manager,
    )

    delivery_error = EmailDeliveryError("Failed to send invitation email.")

    sender = FakeEmailSender(
        error=delivery_error,
    )

    use_case = SendInvitationEmail(
        email_sender=sender,
        token_manager=token_manager,
        invitation_acceptance_url=("https://docket.example.com/accept-invitation"),
    )

    with pytest.raises(EmailDeliveryError):
        use_case.execute(
            invitation=invitation,
            raw_token=raw_token,
            organization_name="ABC Restaurant",
            now=datetime.now(timezone.utc),
        )

    # The invitation was committed before email delivery.
    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )

    assert persisted is not None

    assert persisted.status == InvitationStatus.PENDING

    assert persisted.token_hash == invitation.token_hash

    assert len(sender.calls) == 1


# ============================================================
# TEST 11: RAW TOKEN IS NOT STORED IN DATABASE
# ============================================================


def test_raw_invitation_token_is_not_persisted(
    db_session_factory,
    token_manager,
):

    invitation, raw_token = create_persisted_invitation(
        db_session_factory,
        token_manager,
    )

    persisted = get_persisted_invitation(
        db_session_factory,
        invitation.id,
    )

    assert persisted.token_hash == invitation.token_hash

    assert persisted.token_hash != raw_token

    assert len(persisted.token_hash) == 64

    columns = set(InvitationModel.__table__.columns.keys())

    assert "raw_token" not in columns

    assert "token" not in columns
