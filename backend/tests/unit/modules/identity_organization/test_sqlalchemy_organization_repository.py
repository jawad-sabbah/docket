from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.domain.entities.organization import (
    Organization as DomainOrganization,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization as OrganizationModel,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_organization_repository import (
    SQLAlchemyOrganizationRepository,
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
            OrganizationModel.__table__,
        ],
    )

    with Session(engine) as session:
        yield session

    engine.dispose()


# Helper: Create Domain Organization
def create_organization(
    name="Acme Corporation",
    slug="acme-corporation",
):

    now = datetime.now(timezone.utc)

    return DomainOrganization(
        id=uuid4(),
        name=name,
        slug=slug,
        status="active",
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


# TEST 1: Save organization
def test_save_organization(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization = create_organization()

    repository.save(organization)

    db_session.expire_all()

    result = db_session.get(
        OrganizationModel,
        organization.id,
    )

    assert result is not None

    assert result.id == organization.id
    assert result.name == organization.name
    assert result.slug == organization.slug
    assert result.status == organization.status

    assert_same_datetime(
        result.created_at,
        organization.created_at,
    )

    assert_same_datetime(
        result.updated_at,
        organization.updated_at,
    )


# TEST 2: Get organization by ID
def test_get_organization_by_id(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization = create_organization()

    repository.save(organization)

    result = repository.get_by_id(organization.id)

    assert result is not None

    assert isinstance(
        result,
        DomainOrganization,
    )

    assert result.id == organization.id
    assert result.name == organization.name
    assert result.slug == organization.slug
    assert result.status == organization.status


# TEST 3: Organization not found by ID
def test_get_organization_by_id_not_found(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    result = repository.get_by_id(uuid4())

    assert result is None


# TEST 4: Get organization by slug
def test_get_organization_by_slug(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization = create_organization(
        name="Docket Technologies",
        slug="docket-technologies",
    )

    repository.save(organization)

    result = repository.get_by_slug("docket-technologies")

    assert result is not None

    assert isinstance(
        result,
        DomainOrganization,
    )

    assert result.id == organization.id
    assert result.name == "Docket Technologies"
    assert result.slug == "docket-technologies"
    assert result.status == "active"


# TEST 5: Organization not found by slug
def test_get_organization_by_slug_not_found(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    result = repository.get_by_slug("unknown-organization")

    assert result is None


# TEST 6: Repository returns Domain entity, not SQLAlchemy model
def test_repository_returns_domain_entity(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization = create_organization()

    repository.save(organization)

    result_by_id = repository.get_by_id(organization.id)

    result_by_slug = repository.get_by_slug(organization.slug)

    assert isinstance(
        result_by_id,
        DomainOrganization,
    )

    assert isinstance(
        result_by_slug,
        DomainOrganization,
    )

    assert not isinstance(
        result_by_id,
        OrganizationModel,
    )

    assert not isinstance(
        result_by_slug,
        OrganizationModel,
    )


# TEST 7: Duplicate organization slug rejected
def test_save_organization_duplicate_slug(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization_one = create_organization(
        name="Acme Corporation",
        slug="acme-corporation",
    )

    organization_two = create_organization(
        name="Acme Technologies",
        slug="acme-corporation",
    )

    repository.save(organization_one)

    with pytest.raises(IntegrityError):
        repository.save(organization_two)


# TEST 8: Get organization by ID with row locking
def test_get_organization_by_id_for_update(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    organization = create_organization()

    repository.save(organization)

    result = repository.get_by_id_for_update(organization.id)

    assert result is not None

    assert isinstance(result, DomainOrganization)

    assert result.id == organization.id

    assert result.name == organization.name


# TEST 9: Organization not found with row locking
def test_get_organization_by_id_for_update_not_found(db_session):

    repository = SQLAlchemyOrganizationRepository(db_session)

    result = repository.get_by_id_for_update(uuid4())

    assert result is None
