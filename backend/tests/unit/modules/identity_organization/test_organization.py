from datetime import datetime, timezone
from uuid import uuid4

from app.modules.identity_organization.domain.entities.organization import (
    Organization,
)


# Helper: Create Organization
def create_organization():

    now = datetime.now(timezone.utc)

    return Organization(
        id=uuid4(),
        name="Acme Corporation",
        slug="acme-corporation",
        status="active",
        created_at=now,
        updated_at=now,
    )


# TEST 1: Create organization successfully
def test_create_organization():

    organization = create_organization()

    assert organization.id is not None
    assert organization.name == "Acme Corporation"
    assert organization.slug == "acme-corporation"
    assert organization.status == "active"
    assert organization.created_at is not None
    assert organization.updated_at is not None


# TEST 2: Organization preserves its attributes
def test_organization_attributes():

    organization_id = uuid4()
    now = datetime.now(timezone.utc)

    organization = Organization(
        id=organization_id,
        name="Docket Technologies",
        slug="docket-technologies",
        status="active",
        created_at=now,
        updated_at=now,
    )

    assert organization.id == organization_id
    assert organization.name == "Docket Technologies"
    assert organization.slug == "docket-technologies"
    assert organization.status == "active"
    assert organization.created_at == now
    assert organization.updated_at == now


# TEST 3: Different organizations have different IDs
def test_organizations_have_distinct_ids():

    organization_one = create_organization()
    organization_two = create_organization()

    assert organization_one.id != organization_two.id


# TEST 4: Organization fields can be updated
def test_update_organization_attributes():

    organization = create_organization()

    organization.name = "Updated Corporation"
    organization.slug = "updated-corporation"
    organization.updated_at = datetime.now(timezone.utc)

    assert organization.name == "Updated Corporation"
    assert organization.slug == "updated-corporation"
