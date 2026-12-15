from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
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
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_invitation_repository import (
    SQLAlchemyInvitationRepository,
)


# Helper for date time
def assert_same_utc_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    assert actual == expected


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
        email=f"{uuid4().hex}@example.com",
        password_hash="test-password-hash",
        is_active=True,
        email_verified_at=datetime.now(timezone.utc),
    )

    session.add(user)
    session.flush()

    return user.id


def create_database_organization(session):

    organization = OrganizationModel(
        id=uuid4(),
        name="Test Organization",
        slug=f"test-org-{uuid4().hex[:10]}",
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

    now = datetime.now(timezone.utc)

    membership = MembershipModel(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=MembershipRole.OWNER.value,
        status="active",
        created_at=now,
        updated_at=now,
    )

    session.add(membership)
    session.flush()

    return membership.id


def create_invitation(
    session,
    repository,
    *,
    email="sarah@example.com",
    role=MembershipRole.EDITOR,
    token_hash=None,
    expires_at=None,
    created_at=None,
    status=InvitationStatus.PENDING,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now

    expires_at = expires_at or (created_at + timedelta(days=7))

    user_id = create_database_user(session)

    organization_id = create_database_organization(session)

    membership_id = create_database_membership(
        session,
        user_id,
        organization_id,
    )

    invitation = Invitation(
        id=uuid4(),
        organization_id=organization_id,
        invited_email=EmailAddress(email),
        invited_by_membership_id=membership_id,
        assigned_role=role,
        token_hash=token_hash or uuid4().hex * 2,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )

    repository.add(invitation)

    return invitation


def create_invitation_for_organization(
    session,
    repository,
    organization_id,
    invited_by_membership_id,
    *,
    email,
    created_at=None,
    expires_at=None,
    status=InvitationStatus.PENDING,
):

    now = datetime.now(timezone.utc)

    created_at = created_at or now

    expires_at = expires_at or (created_at + timedelta(days=7))

    invitation = Invitation(
        id=uuid4(),
        organization_id=organization_id,
        invited_email=EmailAddress(email),
        invited_by_membership_id=invited_by_membership_id,
        assigned_role=MembershipRole.EDITOR,
        token_hash=uuid4().hex * 2,
        status=status,
        expires_at=expires_at,
        created_at=created_at,
        updated_at=created_at,
    )

    repository.add(invitation)

    return invitation


# ============================================================
# TEST 1: ADD INVITATION
# ============================================================


def test_add_invitation(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    result = db_session.get(
        InvitationModel,
        invitation.id,
    )

    assert result is not None
    assert result.organization_id == invitation.organization_id
    assert result.invited_email == "sarah@example.com"
    assert result.assigned_role == "editor"
    assert result.token_hash == invitation.token_hash
    assert result.status == "pending"


# ============================================================
# TEST 2: GET INVITATION BY ID
# ============================================================


def test_get_invitation_by_id(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    result = repository.get_by_id(invitation.id)

    assert result is not None
    assert result.id == invitation.id
    assert result.organization_id == invitation.organization_id
    assert result.invited_email == invitation.invited_email
    assert result.invited_by_membership_id == (invitation.invited_by_membership_id)


# ============================================================
# TEST 3: GET INVITATION BY ID NOT FOUND
# ============================================================


def test_get_invitation_by_id_not_found(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    result = repository.get_by_id(uuid4())

    assert result is None


# ============================================================
# TEST 4: GET INVITATION BY ID FOR UPDATE
# ============================================================


def test_get_invitation_by_id_for_update(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    result = repository.get_by_id_for_update(invitation.id)

    assert result is not None
    assert result.id == invitation.id


# ============================================================
# TEST 5: GET INVITATION BY TOKEN HASH
# ============================================================


def test_get_invitation_by_token_hash(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
        token_hash="a" * 64,
    )

    result = repository.get_by_token_hash(invitation.token_hash)

    assert result is not None
    assert result.id == invitation.id


# ============================================================
# TEST 6: INVALID TOKEN HASH RETURNS NONE
# ============================================================


def test_get_invitation_by_invalid_token_hash(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    result = repository.get_by_token_hash("invalid-token-hash")

    assert result is None


# ============================================================
# TEST 7: GET INVITATION BY TOKEN HASH FOR UPDATE
# ============================================================


def test_get_invitation_by_token_hash_for_update(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
        token_hash="b" * 64,
    )

    result = repository.get_by_token_hash_for_update(invitation.token_hash)

    assert result is not None
    assert result.id == invitation.id


# ============================================================
# TEST 8: GET PENDING INVITATION BY EMAIL AND ORGANIZATION
# ============================================================


def test_get_pending_by_email_and_organization(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
        email="Sarah@Example.com",
    )

    result = repository.get_pending_by_email_and_organization(
        invited_email=EmailAddress("sarah@example.com"),
        organization_id=invitation.organization_id,
        now=datetime.now(timezone.utc),
    )

    assert len(result) == 1
    assert result[0].id == invitation.id


# ============================================================
# TEST 9: OTHER ORGANIZATION INVITATIONS ARE EXCLUDED
# ============================================================


def test_pending_invitations_are_organization_scoped(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    first = create_invitation(
        db_session,
        repository,
        email="sarah@example.com",
    )

    create_invitation(
        db_session,
        repository,
        email="sarah@example.com",
    )

    result = repository.get_pending_by_email_and_organization(
        invited_email=EmailAddress("sarah@example.com"),
        organization_id=first.organization_id,
        now=datetime.now(timezone.utc),
    )

    assert len(result) == 1
    assert result[0].id == first.id


# ============================================================
# TEST 10: EXPIRED INVITATIONS ARE EXCLUDED
# ============================================================


def test_pending_query_excludes_expired_invitations(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    now = datetime.now(timezone.utc)

    expires_at = now - timedelta(days=1)

    invitation = create_invitation(
        db_session,
        repository,
        expires_at=expires_at,
        created_at=expires_at - timedelta(days=7),
    )

    result = repository.get_pending_by_email_and_organization(
        invited_email=invitation.invited_email,
        organization_id=invitation.organization_id,
        now=now,
    )

    assert result == []


# ============================================================
# TEST 11: NON-PENDING INVITATIONS ARE EXCLUDED
# ============================================================


@pytest.mark.parametrize(
    "status",
    [
        InvitationStatus.ACCEPTED,
        InvitationStatus.REVOKED,
        InvitationStatus.EXPIRED,
    ],
)
def test_pending_query_excludes_non_pending_invitations(
    db_session,
    status,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
        status=status,
    )

    result = repository.get_pending_by_email_and_organization(
        invited_email=invitation.invited_email,
        organization_id=invitation.organization_id,
        now=datetime.now(timezone.utc),
    )

    assert result == []


# ============================================================
# TEST 12: UPDATE INVITATION
# ============================================================


def test_update_invitation(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    now = datetime.now(timezone.utc)

    invitation.revoke(now)

    repository.update(invitation)

    db_session.expire_all()

    result = db_session.get(
        InvitationModel,
        invitation.id,
    )

    assert result.status == "revoked"

    assert_same_utc_datetime(
        result.revoked_at,
        now,
    )

    assert_same_utc_datetime(
        result.updated_at,
        now,
    )


# ============================================================
# TEST 13: UPDATE NONEXISTENT INVITATION
# ============================================================


def test_update_nonexistent_invitation(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    now = datetime.now(timezone.utc)

    invitation = Invitation(
        id=uuid4(),
        organization_id=uuid4(),
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash="c" * 64,
        status=InvitationStatus.PENDING,
        expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )

    with pytest.raises(
        LookupError,
        match="Invitation not found.",
    ):
        repository.update(invitation)


# ============================================================
# TEST 14: GET INVITATION BY ID WITHIN ORGANIZATION FOR UPDATE
# ============================================================


def test_get_by_id_for_organization_for_update(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    result = repository.get_by_id_for_organization_for_update(
        invitation_id=invitation.id,
        organization_id=invitation.organization_id,
    )

    assert result is not None
    assert result.id == invitation.id
    assert result.organization_id == invitation.organization_id


# ============================================================
# TEST 15: WRONG ORGANIZATION CANNOT RETRIEVE INVITATION
# ============================================================


def test_get_by_id_for_update_rejects_wrong_organization(
    db_session,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    invitation = create_invitation(
        db_session,
        repository,
    )

    result = repository.get_by_id_for_organization_for_update(
        invitation_id=invitation.id,
        organization_id=uuid4(),
    )

    assert result is None


# ============================================================
# TEST 16: UNKNOWN INVITATION RETURNS NONE
# ============================================================


def test_get_by_id_for_update_not_found(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    result = repository.get_by_id_for_organization_for_update(
        invitation_id=uuid4(),
        organization_id=uuid4(),
    )

    assert result is None


# ============================================================
# TEST 17: GET PAGINATED PENDING INVITATIONS
# ============================================================


def test_get_pending_page_by_organization(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    now = datetime.now(timezone.utc)

    organization_id = create_database_organization(db_session)

    inviter_user_id = create_database_user(db_session)

    inviter_membership_id = create_database_membership(
        db_session,
        inviter_user_id,
        organization_id,
    )

    first = create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="first@example.com",
        created_at=now - timedelta(days=3),
    )

    second = create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="second@example.com",
        created_at=now - timedelta(days=2),
    )

    # Expired pending invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="expired@example.com",
        created_at=now - timedelta(days=8),
        expires_at=now - timedelta(days=1),
    )

    # Accepted invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="accepted@example.com",
        status=InvitationStatus.ACCEPTED,
    )

    # Revoked invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="revoked@example.com",
        status=InvitationStatus.REVOKED,
    )

    # Explicitly expired invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="expired-status@example.com",
        status=InvitationStatus.EXPIRED,
    )

    result = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=0,
        limit=20,
    )

    assert len(result) == 2

    assert [invitation.id for invitation in result] == [
        first.id,
        second.id,
    ]

    assert all(invitation.status == InvitationStatus.PENDING for invitation in result)

    assert all(invitation.expires_at > now for invitation in result)


# ============================================================
# TEST 18: PENDING INVITATIONS ARE ORGANIZATION-SCOPED
# ============================================================


def test_get_pending_page_by_organization_excludes_other_organizations(
    db_session,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    user_a = create_database_user(db_session)

    user_b = create_database_user(db_session)

    inviter_a = create_database_membership(
        db_session,
        user_a,
        organization_a,
    )

    inviter_b = create_database_membership(
        db_session,
        user_b,
        organization_b,
    )

    first = create_invitation_for_organization(
        db_session,
        repository,
        organization_a,
        inviter_a,
        email="first@example.com",
    )

    create_invitation_for_organization(
        db_session,
        repository,
        organization_b,
        inviter_b,
        email="second@example.com",
    )

    result = repository.get_pending_page_by_organization(
        organization_id=organization_a,
        now=datetime.now(timezone.utc),
        offset=0,
        limit=20,
    )

    assert len(result) == 1

    assert result[0].id == first.id

    assert result[0].organization_id == organization_a


# ============================================================
# TEST 19: PENDING INVITATION PAGINATION
# ============================================================


def test_get_pending_page_by_organization_returns_different_pages(
    db_session,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_id = create_database_organization(db_session)

    user_id = create_database_user(db_session)

    inviter_membership_id = create_database_membership(
        db_session,
        user_id,
        organization_id,
    )

    now = datetime.now(timezone.utc)

    base_time = now - timedelta(days=2)

    expected_ids = []

    for index in range(5):
        invitation = create_invitation_for_organization(
            db_session,
            repository,
            organization_id,
            inviter_membership_id,
            email=f"user{index}@example.com",
            created_at=base_time + timedelta(minutes=index),
        )

        expected_ids.append(invitation.id)

    first_page = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=0,
        limit=2,
    )

    second_page = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=2,
        limit=2,
    )

    third_page = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=4,
        limit=2,
    )

    assert [item.id for item in first_page] == expected_ids[:2]

    assert [item.id for item in second_page] == expected_ids[2:4]

    assert [item.id for item in third_page] == expected_ids[4:]


# ============================================================
# TEST 20: COUNT PENDING INVITATIONS BY ORGANIZATION
# ============================================================


def test_count_pending_by_organization(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_id = create_database_organization(db_session)

    user_id = create_database_user(db_session)

    inviter_membership_id = create_database_membership(
        db_session,
        user_id,
        organization_id,
    )

    now = datetime.now(timezone.utc)

    # Two valid pending invitations.
    for index in range(2):
        create_invitation_for_organization(
            db_session,
            repository,
            organization_id,
            inviter_membership_id,
            email=f"pending{index}@example.com",
        )

    # Expired pending invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="expired@example.com",
        created_at=now - timedelta(days=8),
        expires_at=now - timedelta(days=1),
    )

    # Accepted invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="accepted@example.com",
        status=InvitationStatus.ACCEPTED,
    )

    # Revoked invitation.
    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="revoked@example.com",
        status=InvitationStatus.REVOKED,
    )

    result = repository.count_pending_by_organization(
        organization_id=organization_id,
        now=now,
    )

    assert result == 2


# ============================================================
# TEST 21: COUNT IS ORGANIZATION-SCOPED
# ============================================================


def test_count_pending_by_organization_excludes_other_organizations(
    db_session,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    user_a = create_database_user(db_session)

    user_b = create_database_user(db_session)

    inviter_a = create_database_membership(
        db_session,
        user_a,
        organization_a,
    )

    inviter_b = create_database_membership(
        db_session,
        user_b,
        organization_b,
    )

    create_invitation_for_organization(
        db_session,
        repository,
        organization_a,
        inviter_a,
        email="a@example.com",
    )

    create_invitation_for_organization(
        db_session,
        repository,
        organization_b,
        inviter_b,
        email="b@example.com",
    )

    result = repository.count_pending_by_organization(
        organization_id=organization_a,
        now=datetime.now(timezone.utc),
    )

    assert result == 1


# ============================================================
# TEST 22: EMPTY PENDING INVITATION PAGE
# ============================================================


def test_get_pending_page_by_organization_empty(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_id = create_database_organization(db_session)

    now = datetime.now(timezone.utc)

    result = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=0,
        limit=20,
    )

    assert result == []


# ============================================================
# TEST 23: EMPTY ORGANIZATION PENDING COUNT
# ============================================================


def test_count_pending_by_organization_empty(db_session):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.count_pending_by_organization(
        organization_id=organization_id,
        now=datetime.now(timezone.utc),
    )

    assert result == 0


# ============================================================
# TEST 24: INVITATION EXPIRING EXACTLY NOW IS EXCLUDED
# ============================================================


def test_get_pending_page_excludes_invitation_expiring_now(
    db_session,
):

    repository = SQLAlchemyInvitationRepository(db_session)

    organization_id = create_database_organization(db_session)

    user_id = create_database_user(db_session)

    inviter_membership_id = create_database_membership(
        db_session,
        user_id,
        organization_id,
    )

    now = datetime.now(timezone.utc)

    create_invitation_for_organization(
        db_session,
        repository,
        organization_id,
        inviter_membership_id,
        email="boundary@example.com",
        created_at=now - timedelta(days=7),
        expires_at=now,
    )

    result = repository.get_pending_page_by_organization(
        organization_id=organization_id,
        now=now,
        offset=0,
        limit=20,
    )

    assert result == []

    assert (
        repository.count_pending_by_organization(
            organization_id=organization_id,
            now=now,
        )
        == 0
    )
