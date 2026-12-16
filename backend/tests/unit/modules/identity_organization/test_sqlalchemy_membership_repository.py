from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.domain.entities.membership import (
    Membership as DomainMembership,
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
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_membership_repository import (
    SQLAlchemyMembershipRepository,
)


# Database Fixture
@pytest.fixture
def db_session():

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

    with Session(engine) as session:
        yield session

    engine.dispose()


# Helper: Create database user
def create_database_user(db_session):

    now = datetime.now(timezone.utc)

    user = UserModel(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=f"sarah-{uuid4().hex[:8]}@example.com",
        password_hash="hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=now,
    )

    db_session.add(user)
    db_session.flush()

    return user.id


# Helper: Create database organization
def create_database_organization(db_session):

    now = datetime.now(timezone.utc)

    organization = OrganizationModel(
        id=uuid4(),
        name="Acme Corporation",
        slug=f"acme-{uuid4().hex[:8]}",
        status="active",
        created_at=now,
        updated_at=now,
    )

    db_session.add(organization)
    db_session.flush()

    return organization.id


# Helper: Create Domain Membership
def create_membership(
    user_id, organization_id, role=MembershipRole.OWNER, status="active"
):

    now = datetime.now(timezone.utc)

    return DomainMembership(
        id=uuid4(),
        user_id=user_id,
        organization_id=organization_id,
        role=role,
        status=status,
        created_at=now,
        updated_at=now,
    )


# Helper: Compare timezone-aware datetimes
def assert_same_datetime(actual, expected):

    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=timezone.utc)

    if expected.tzinfo is None:
        expected = expected.replace(tzinfo=timezone.utc)

    assert actual == expected


# TEST 1: Save membership
def test_save_membership(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
    )

    repository.save(membership)

    db_session.expire_all()

    result = db_session.get(
        MembershipModel,
        membership.id,
    )

    assert result is not None

    assert result.id == membership.id
    assert result.user_id == user_id
    assert result.organization_id == organization_id
    assert result.role == "owner"
    assert result.status == "active"

    assert_same_datetime(
        result.created_at,
        membership.created_at,
    )


# TEST 2: Get membership by ID within an organization
def test_get_membership_by_id_for_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    result = repository.get_by_id_for_organization(
        membership_id=membership.id,
        organization_id=organization_id,
    )

    assert result is not None

    assert isinstance(result, DomainMembership)

    assert result.id == membership.id
    assert result.user_id == user_id
    assert result.organization_id == organization_id
    assert result.role == MembershipRole.EDITOR
    assert result.status == "active"


# TEST 3: Membership not found within organization
def test_get_membership_by_id_for_organization_not_found(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    result = repository.get_by_id_for_organization(
        membership_id=uuid4(),
        organization_id=uuid4(),
    )

    assert result is None


# TEST 4: Cannot retrieve another organization's membership
def test_get_membership_by_id_for_wrong_organization(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_b,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    # Attempt to retrieve Organization B's membership
    # while operating within Organization A.

    result = repository.get_by_id_for_organization(
        membership_id=membership.id,
        organization_id=organization_a,
    )

    assert result is None


# TEST 5: Membership not found by user and organization
def test_get_by_user_and_organization_not_found(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    result = repository.get_by_user_and_organization(
        user_id=uuid4(),
        organization_id=uuid4(),
    )

    assert result is None


# TEST 6: Get all memberships belonging to a user
def test_get_all_by_user(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_one = create_database_organization(db_session)

    organization_two = create_database_organization(db_session)

    membership_one = create_membership(
        user_id,
        organization_one,
        MembershipRole.OWNER,
    )

    membership_two = create_membership(
        user_id,
        organization_two,
        MembershipRole.EDITOR,
    )

    repository.save(membership_one)
    repository.save(membership_two)

    result = repository.get_all_by_user(user_id)

    assert len(result) == 2

    assert all(isinstance(item, DomainMembership) for item in result)

    assert {item.organization_id for item in result} == {
        organization_one,
        organization_two,
    }

    assert {item.role for item in result} == {
        MembershipRole.OWNER,
        MembershipRole.EDITOR,
    }


# TEST 7: User with no memberships returns empty list
def test_get_all_by_user_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    result = repository.get_all_by_user(user_id)

    assert result == []


# TEST 8: Memberships are isolated by user
def test_get_all_by_user_does_not_return_other_users_memberships(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_one = create_database_user(db_session)

    user_two = create_database_user(db_session)

    organization_one = create_database_organization(db_session)

    organization_two = create_database_organization(db_session)

    membership_one = create_membership(
        user_one,
        organization_one,
    )

    membership_two = create_membership(
        user_two,
        organization_two,
    )

    repository.save(membership_one)
    repository.save(membership_two)

    result = repository.get_all_by_user(user_one)

    assert len(result) == 1

    assert result[0].user_id == user_one

    assert result[0].organization_id == organization_one


# TEST 9: Duplicate user and organization membership rejected
def test_duplicate_user_organization_membership_rejected(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership_one = create_membership(
        user_id,
        organization_id,
        MembershipRole.OWNER,
    )

    membership_two = create_membership(
        user_id,
        organization_id,
        MembershipRole.EDITOR,
    )

    repository.save(membership_one)

    with pytest.raises(IntegrityError):
        repository.save(membership_two)


# TEST 10: Get all memberships belonging to one organization
def test_get_all_by_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_one = create_database_user(db_session)
    user_two = create_database_user(db_session)
    user_three = create_database_user(db_session)

    organization_a = create_database_organization(db_session)
    organization_b = create_database_organization(db_session)

    membership_a1 = create_membership(
        user_one,
        organization_a,
        MembershipRole.OWNER,
    )

    membership_a2 = create_membership(
        user_two,
        organization_a,
        MembershipRole.EDITOR,
    )

    membership_b1 = create_membership(
        user_three,
        organization_b,
        MembershipRole.VIEWER,
    )

    repository.save(membership_a1)
    repository.save(membership_a2)
    repository.save(membership_b1)

    result = repository.get_all_by_organization(organization_a)

    assert len(result) == 2

    assert {membership.id for membership in result} == {
        membership_a1.id,
        membership_a2.id,
    }

    assert all(membership.organization_id == organization_a for membership in result)


# TEST 11: Organization with no memberships returns empty list
def test_get_all_by_organization_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.get_all_by_organization(organization_id)

    assert result == []


# TEST 12: Count memberships within one organization
def test_count_by_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_one = create_database_user(db_session)
    user_two = create_database_user(db_session)
    user_three = create_database_user(db_session)

    organization_a = create_database_organization(db_session)
    organization_b = create_database_organization(db_session)

    repository.save(
        create_membership(
            user_one,
            organization_a,
            MembershipRole.OWNER,
        )
    )

    repository.save(
        create_membership(
            user_two,
            organization_a,
            MembershipRole.EDITOR,
        )
    )

    repository.save(
        create_membership(
            user_three,
            organization_b,
            MembershipRole.VIEWER,
        )
    )

    result = repository.count_by_organization(organization_a)

    assert result == 2


# TEST 13: Organization with no memberships has count zero
def test_count_by_organization_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.count_by_organization(organization_id)

    assert result == 0


# TEST 14: Membership counts are isolated between organizations
def test_count_by_organization_isolated(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_one = create_database_user(db_session)
    user_two = create_database_user(db_session)

    organization_a = create_database_organization(db_session)
    organization_b = create_database_organization(db_session)

    repository.save(create_membership(user_one, organization_a))

    repository.save(create_membership(user_two, organization_b))

    count_a = repository.count_by_organization(organization_a)

    count_b = repository.count_by_organization(organization_b)

    assert count_a == 1
    assert count_b == 1


# ============================================================
# TEST 15: UPDATE EXISTING MEMBERSHIP
# ============================================================


def test_update_membership(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
        MembershipRole.VIEWER,
        status="inactive",
    )

    repository.save(membership)

    # Retrieve the domain membership.
    existing_membership = repository.get_by_user_and_organization(
        user_id,
        organization_id,
    )

    assert existing_membership is not None

    # Reactivate the membership using the invitation role.
    updated_at = existing_membership.updated_at + timedelta(minutes=5)

    existing_membership.reactivate(
        role=MembershipRole.EDITOR,
        now=updated_at,
    )

    repository.update(existing_membership)

    # Reload the database record.
    db_session.expire_all()

    persisted = db_session.get(
        MembershipModel,
        membership.id,
    )

    assert persisted is not None

    assert persisted.id == membership.id

    assert persisted.user_id == user_id

    assert persisted.organization_id == organization_id

    assert persisted.role == MembershipRole.EDITOR.value

    assert persisted.status == "active"

    assert_same_datetime(
        persisted.updated_at,
        updated_at,
    )


# ============================================================
# TEST 16: UPDATE NON-EXISTING MEMBERSHIP
# ============================================================


def test_update_membership_not_found(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
    )

    with pytest.raises(
        LookupError,
        match="Membership not found.",
    ):
        repository.update(membership)


# ============================================================
# TEST 17: UPDATE DOES NOT CHANGE MEMBERSHIP IDENTITY
# ============================================================


def test_update_membership_preserves_identity_fields(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
        MembershipRole.VIEWER,
        status="inactive",
    )

    original_id = membership.id

    original_created_at = membership.created_at

    repository.save(membership)

    existing_membership = repository.get_by_user_and_organization(
        user_id,
        organization_id,
    )

    assert existing_membership is not None

    updated_at = existing_membership.updated_at + timedelta(minutes=5)

    existing_membership.reactivate(
        role=MembershipRole.CONTRIBUTOR,
        now=updated_at,
    )

    repository.update(existing_membership)

    db_session.expire_all()

    persisted = db_session.get(
        MembershipModel,
        original_id,
    )

    assert persisted.id == original_id

    assert persisted.user_id == user_id

    assert persisted.organization_id == organization_id

    assert_same_datetime(
        persisted.created_at,
        original_created_at,
    )

    assert persisted.role == MembershipRole.CONTRIBUTOR.value

    assert persisted.status == "active"


# ============================================================
# TEST 18: GET PAGINATED MEMBERSHIPS BY ORGANIZATION
# ============================================================


def test_get_page_by_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    base_time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    expected_memberships = []

    # Create five memberships in organization A.
    for index in range(5):
        user_id = create_database_user(db_session)

        membership = create_membership(
            user_id,
            organization_a,
            MembershipRole.EDITOR,
        )

        membership.created_at = base_time + timedelta(minutes=index)

        repository.save(membership)

        expected_memberships.append(membership)

    # Create another membership in organization B.
    other_user_id = create_database_user(db_session)

    other_membership = create_membership(
        other_user_id,
        organization_b,
    )

    repository.save(other_membership)

    result = repository.get_page_by_organization(
        organization_id=organization_a,
        offset=0,
        limit=2,
    )

    assert len(result) == 2

    assert all(membership.organization_id == organization_a for membership in result)

    assert [membership.id for membership in result] == [
        expected_memberships[0].id,
        expected_memberships[1].id,
    ]


# ============================================================
# TEST 19: PAGINATION RETURNS DIFFERENT PAGES
# ============================================================


def test_get_page_by_organization_returns_different_pages(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    base_time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    expected_ids = []

    for index in range(5):
        user_id = create_database_user(db_session)

        membership = create_membership(
            user_id,
            organization_id,
        )

        membership.created_at = base_time + timedelta(minutes=index)

        repository.save(membership)

        expected_ids.append(membership.id)

    first_page = repository.get_page_by_organization(
        organization_id=organization_id,
        offset=0,
        limit=2,
    )

    second_page = repository.get_page_by_organization(
        organization_id=organization_id,
        offset=2,
        limit=2,
    )

    third_page = repository.get_page_by_organization(
        organization_id=organization_id,
        offset=4,
        limit=2,
    )

    assert [item.id for item in first_page] == expected_ids[:2]

    assert [item.id for item in second_page] == expected_ids[2:4]

    assert [item.id for item in third_page] == expected_ids[4:]

    assert len({item.id for item in first_page + second_page + third_page}) == 5


# ============================================================
# TEST 20: EMPTY PAGE FOR ORGANIZATION WITHOUT MEMBERS
# ============================================================


def test_get_page_by_organization_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.get_page_by_organization(
        organization_id=organization_id,
        offset=0,
        limit=20,
    )

    assert result == []


# ============================================================
# TEST 21: OFFSET BEYOND AVAILABLE RECORDS
# ============================================================


def test_get_page_by_organization_offset_beyond_records(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    user_id = create_database_user(db_session)

    membership = create_membership(
        user_id,
        organization_id,
    )

    repository.save(membership)

    result = repository.get_page_by_organization(
        organization_id=organization_id,
        offset=100,
        limit=20,
    )

    assert result == []


# ============================================================
# TEST: GET MEMBERSHIPS BY IDS WITHIN ORGANIZATION
# ============================================================


def test_get_by_ids_for_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_one = create_database_user(db_session)
    user_two = create_database_user(db_session)
    user_three = create_database_user(db_session)

    organization_a = create_database_organization(db_session)
    organization_b = create_database_organization(db_session)

    membership_one = create_membership(
        user_one,
        organization_a,
        MembershipRole.OWNER,
    )

    membership_two = create_membership(
        user_two,
        organization_a,
        MembershipRole.EDITOR,
    )

    membership_three = create_membership(
        user_three,
        organization_b,
        MembershipRole.VIEWER,
    )

    repository.save(membership_one)
    repository.save(membership_two)
    repository.save(membership_three)

    result = repository.get_by_ids_for_organization(
        membership_ids=[
            membership_one.id,
            membership_two.id,
            membership_three.id,
        ],
        organization_id=organization_a,
    )

    assert len(result) == 2

    assert {membership.id for membership in result} == {
        membership_one.id,
        membership_two.id,
    }

    assert all(membership.organization_id == organization_a for membership in result)


def test_get_by_ids_for_organization_prevents_cross_tenant_access(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_b,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    result = repository.get_by_ids_for_organization(
        membership_ids=[membership.id],
        organization_id=organization_a,
    )

    assert result == []


def test_get_by_ids_for_organization_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.get_by_ids_for_organization(
        membership_ids=[],
        organization_id=organization_id,
    )

    assert result == []


def test_get_by_ids_for_organization_ignores_unknown_ids(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
    )

    repository.save(membership)

    result = repository.get_by_ids_for_organization(
        membership_ids=[
            membership.id,
            uuid4(),
        ],
        organization_id=organization_id,
    )

    assert len(result) == 1

    assert result[0].id == membership.id


# ============================================================
# TEST: ORGANIZATION MEMBERSHIP LISTING INDEX EXISTS
# ============================================================


def test_membership_organization_listing_index_exists(
    db_session,
):

    indexes = inspect(db_session.get_bind()).get_indexes("membership")

    index = next(
        (
            item
            for item in indexes
            if item["name"] == ("ix_membership_organization_created_at_id")
        ),
        None,
    )

    assert index is not None

    assert index["column_names"] == [
        "organization_id",
        "created_at",
        "id",
    ]


# ============================================================
# TEST: GET MEMBERSHIP BY ID FOR UPDATE
# ============================================================


def test_get_membership_by_id_for_update(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    result = repository.get_by_id_for_update(
        membership_id=membership.id,
        organization_id=organization_id,
    )

    assert result is not None

    assert result.id == membership.id

    assert result.organization_id == organization_id

    assert result.role == MembershipRole.EDITOR


# ============================================================
# TEST: GET MEMBERSHIP FOR UPDATE WITH WRONG ORGANIZATION
# ============================================================


def test_get_membership_for_update_wrong_organization(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_a,
    )

    repository.save(membership)

    result = repository.get_by_id_for_update(
        membership_id=membership.id,
        organization_id=organization_b,
    )

    assert result is None


# ============================================================
# TEST: GET NONEXISTENT MEMBERSHIP FOR UPDATE
# ============================================================


def test_get_membership_for_update_not_found(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.get_by_id_for_update(
        membership_id=uuid4(),
        organization_id=organization_id,
    )

    assert result is None


# ============================================================
# TEST: COUNT ACTIVE ORGANIZATION OWNERS
# ============================================================


def test_count_active_owners_by_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    # First active Owner.
    owner_one = create_membership(
        create_database_user(db_session),
        organization_id,
        MembershipRole.OWNER,
        status="active",
    )

    # Second active Owner.
    owner_two = create_membership(
        create_database_user(db_session),
        organization_id,
        MembershipRole.OWNER,
        status="active",
    )

    # Inactive Owner must not be counted.
    owner_three = create_membership(
        create_database_user(db_session),
        organization_id,
        MembershipRole.OWNER,
        status="inactive",
    )

    # Active Editor must not be counted.
    editor = create_membership(
        create_database_user(db_session),
        organization_id,
        MembershipRole.EDITOR,
        status="active",
    )

    repository.save(owner_one)
    repository.save(owner_two)
    repository.save(owner_three)
    repository.save(editor)

    result = repository.count_active_owners_by_organization(organization_id)

    assert result == 2


# ============================================================
# TEST: NO ACTIVE OWNERS
# ============================================================


def test_count_active_owners_empty(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_id = create_database_organization(db_session)

    result = repository.count_active_owners_by_organization(organization_id)

    assert result == 0


# ============================================================
# TEST: ACTIVE OWNER COUNT IS ORGANIZATION-SCOPED
# ============================================================


def test_count_active_owners_organization_isolation(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    repository.save(
        create_membership(
            create_database_user(db_session),
            organization_a,
            MembershipRole.OWNER,
        )
    )

    repository.save(
        create_membership(
            create_database_user(db_session),
            organization_b,
            MembershipRole.OWNER,
        )
    )

    assert repository.count_active_owners_by_organization(organization_a) == 1

    assert repository.count_active_owners_by_organization(organization_b) == 1


# ============================================================
# TEST: UPDATE MEMBERSHIP WITH ORGANIZATION SCOPE
# ============================================================


def test_update_membership_for_organization(db_session):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_id = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_id,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    existing = repository.get_by_id_for_organization(
        membership.id,
        organization_id,
    )

    assert existing is not None

    # SQLite may return naive timestamps even when
    # DateTime(timezone=True) is configured.
    updated_at = existing.updated_at

    if updated_at.tzinfo is None or updated_at.utcoffset() is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)

    updated_at += timedelta(minutes=5)

    existing.change_role(
        new_role=MembershipRole.CONTRIBUTOR,
        now=updated_at,
    )

    repository.update_for_organization(
        membership=existing,
        organization_id=organization_id,
    )

    db_session.expire_all()

    persisted = db_session.get(
        MembershipModel,
        membership.id,
    )

    assert persisted is not None

    assert persisted.role == MembershipRole.CONTRIBUTOR.value

    assert persisted.status == "active"

    assert_same_datetime(
        persisted.updated_at,
        updated_at,
    )


# ============================================================
# TEST: UPDATE REJECTS WRONG ORGANIZATION
# ============================================================


def test_update_membership_for_wrong_organization(
    db_session,
):

    repository = SQLAlchemyMembershipRepository(db_session)

    user_id = create_database_user(db_session)

    organization_a = create_database_organization(db_session)

    organization_b = create_database_organization(db_session)

    membership = create_membership(
        user_id,
        organization_a,
        MembershipRole.EDITOR,
    )

    repository.save(membership)

    existing = repository.get_by_id_for_organization(
        membership.id,
        organization_a,
    )

    assert existing is not None

    with pytest.raises(
        ValueError,
        match="Membership organization does not match",
    ):
        repository.update_for_organization(
            membership=existing,
            organization_id=organization_b,
        )

    persisted = db_session.get(
        MembershipModel,
        membership.id,
    )

    assert persisted.role == MembershipRole.EDITOR.value
