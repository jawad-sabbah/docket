from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.organization_dto import (
    CreateOrganizationInput,
)
from app.modules.identity_organization.application.exceptions import (
    OrganizationSlugUnavailableError,
)
from app.modules.identity_organization.application.use_cases.create_organization import (
    CreateOrganization,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)

SUCCESSFUL_NAME = "Acme Corporation"


# Fake Organization Repository
class FakeOrganizationRepository:
    def __init__(
        self,
        existing_slugs=None,
        always_taken=False,
        should_fail=False,
        events=None,
    ):

        self.existing_slugs = set(existing_slugs or [])
        self.always_taken = always_taken
        self.should_fail = should_fail
        self.events = events if events is not None else []

        self.saved_organizations = []
        self.checked_slugs = []

    def get_by_slug(self, slug):

        self.events.append("organization.get_by_slug")

        self.checked_slugs.append(slug)

        if self.always_taken or slug in self.existing_slugs:
            return object()

        return None

    def save(self, organization):

        self.events.append("organization.save")

        if self.should_fail:
            raise RuntimeError("Organization save failed.")

        self.saved_organizations.append(organization)

        self.existing_slugs.add(organization.slug)


# Fake Membership Repository
class FakeMembershipRepository:
    def __init__(
        self,
        should_fail=False,
        events=None,
    ):

        self.should_fail = should_fail
        self.events = events if events is not None else []

        self.saved_memberships = []

    def save(self, membership):

        self.events.append("membership.save")

        if self.should_fail:
            raise RuntimeError("Membership save failed.")

        self.saved_memberships.append(membership)


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(
        self,
        existing_slugs=None,
        always_taken=False,
        organization_save_should_fail=False,
        membership_save_should_fail=False,
    ):

        self.events = []

        self.organizations = FakeOrganizationRepository(
            existing_slugs=existing_slugs,
            always_taken=always_taken,
            should_fail=organization_save_should_fail,
            events=self.events,
        )

        self.memberships = FakeMembershipRepository(
            should_fail=membership_save_should_fail,
            events=self.events,
        )

        self.committed = False
        self.rolled_back = False

    def __enter__(self):

        self.events.append("enter")

        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if exc_type is not None and not self.committed:
            self.rollback()

        self.events.append("exit")

        return False

    def commit(self):

        self.events.append("commit")

        self.committed = True

    def rollback(self):

        self.events.append("rollback")

        self.rolled_back = True


# Helper: Create Use Case
def create_use_case(uow):

    return CreateOrganization(
        unit_of_work_factory=lambda: uow,
    )


# Helper: Create Input
def create_input(name=SUCCESSFUL_NAME):

    return CreateOrganizationInput(
        name=name,
    )


# TEST 1: Successful organization creation
def test_create_organization_success():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    owner_user_id = uuid4()

    result = use_case.execute(
        create_input(),
        owner_user_id=owner_user_id,
    )

    assert result.name == "Acme Corporation"
    assert result.slug == "acme-corporation"
    assert result.status == "active"
    assert result.role == MembershipRole.OWNER

    assert len(uow.organizations.saved_organizations) == 1
    assert len(uow.memberships.saved_memberships) == 1

    assert uow.committed is True
    assert uow.rolled_back is False


# TEST 2: Organization name is normalized
def test_create_organization_normalizes_name():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    result = use_case.execute(
        create_input("  Acme     Corporation  "),
        owner_user_id=uuid4(),
    )

    assert result.name == "Acme Corporation"

    assert result.slug == "acme-corporation"


# TEST 3: Base slug is generated
def test_create_organization_generates_base_slug():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    result = use_case.execute(
        create_input("Docket Technologies"),
        owner_user_id=uuid4(),
    )

    assert result.slug == "docket-technologies"

    assert uow.organizations.checked_slugs[0] == ("docket-technologies")


# TEST 4: Existing slug collision
def test_create_organization_handles_slug_collision():

    uow = FakeUnitOfWork(
        existing_slugs={
            "acme-corporation",
        }
    )

    use_case = create_use_case(uow)

    result = use_case.execute(
        create_input(),
        owner_user_id=uuid4(),
    )

    assert result.slug == "acme-corporation-2"

    assert uow.organizations.checked_slugs == [
        "acme-corporation",
        "acme-corporation-2",
    ]


# TEST 5: Multiple slug collisions
def test_create_organization_handles_multiple_slug_collisions():

    uow = FakeUnitOfWork(
        existing_slugs={
            "acme-corporation",
            "acme-corporation-2",
            "acme-corporation-3",
        }
    )

    use_case = create_use_case(uow)

    result = use_case.execute(
        create_input(),
        owner_user_id=uuid4(),
    )

    assert result.slug == "acme-corporation-4"

    assert len(uow.organizations.checked_slugs) == 4


# TEST 6: Owner membership is created automatically
def test_create_organization_creates_owner_membership():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    owner_user_id = uuid4()

    result = use_case.execute(
        create_input(),
        owner_user_id=owner_user_id,
    )

    membership = uow.memberships.saved_memberships[0]

    assert isinstance(membership, Membership)

    assert membership.user_id == owner_user_id

    assert membership.organization_id == result.id

    assert membership.role == MembershipRole.OWNER

    assert membership.status == "active"


# TEST 7: Membership belongs to authenticated user
def test_create_organization_uses_provided_owner_user_id():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    authenticated_user_id = uuid4()

    use_case.execute(
        create_input(),
        owner_user_id=authenticated_user_id,
    )

    membership = uow.memberships.saved_memberships[0]

    assert membership.user_id == authenticated_user_id


# TEST 8: Organization and membership use same transaction
def test_create_organization_commits_both_records():

    uow = FakeUnitOfWork()

    use_case = create_use_case(uow)

    result = use_case.execute(
        create_input(),
        owner_user_id=uuid4(),
    )

    organization = uow.organizations.saved_organizations[0]

    membership = uow.memberships.saved_memberships[0]

    assert organization.id == result.id

    assert membership.organization_id == organization.id

    assert uow.events.index("organization.save") < (uow.events.index("membership.save"))

    assert uow.events.index("membership.save") < (uow.events.index("commit"))

    assert uow.committed is True


# TEST 9: Membership save failure rolls back
def test_create_organization_membership_failure_rolls_back():

    uow = FakeUnitOfWork(
        membership_save_should_fail=True,
    )

    use_case = create_use_case(uow)

    with pytest.raises(
        RuntimeError,
        match="Membership save failed.",
    ):
        use_case.execute(
            create_input(),
            owner_user_id=uuid4(),
        )

    assert uow.committed is False

    assert uow.rolled_back is True

    assert "rollback" in uow.events

    assert "commit" not in uow.events


# TEST 10: Organization save failure rolls back
def test_create_organization_save_failure_rolls_back():

    uow = FakeUnitOfWork(
        organization_save_should_fail=True,
    )

    use_case = create_use_case(uow)

    with pytest.raises(
        RuntimeError,
        match="Organization save failed.",
    ):
        use_case.execute(
            create_input(),
            owner_user_id=uuid4(),
        )

    assert uow.committed is False

    assert uow.rolled_back is True

    assert uow.memberships.saved_memberships == []


# TEST 11: No available slug
def test_create_organization_no_available_slug():

    uow = FakeUnitOfWork(
        always_taken=True,
    )

    use_case = create_use_case(uow)

    with pytest.raises(OrganizationSlugUnavailableError):
        use_case.execute(
            create_input(),
            owner_user_id=uuid4(),
        )

    assert len(uow.organizations.checked_slugs) == 1000

    assert uow.organizations.saved_organizations == []

    assert uow.memberships.saved_memberships == []

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 12: User can create multiple organizations
def test_user_can_create_multiple_organizations():

    owner_user_id = uuid4()

    first_uow = FakeUnitOfWork()
    second_uow = FakeUnitOfWork()

    uow_queue = [first_uow, second_uow]

    def unit_of_work_factory():
        return uow_queue.pop(0)

    use_case = CreateOrganization(
        unit_of_work_factory=unit_of_work_factory,
    )

    first_result = use_case.execute(
        create_input("Acme Corporation"),
        owner_user_id=owner_user_id,
    )

    second_result = use_case.execute(
        create_input("Docket Technologies"),
        owner_user_id=owner_user_id,
    )

    first_membership = first_uow.memberships.saved_memberships[0]

    second_membership = second_uow.memberships.saved_memberships[0]

    assert first_result.id != second_result.id

    assert first_membership.user_id == owner_user_id

    assert second_membership.user_id == owner_user_id

    assert first_membership.organization_id != (second_membership.organization_id)

    assert first_membership.role == MembershipRole.OWNER

    assert second_membership.role == MembershipRole.OWNER


# TEST 13: Invalid organization name does not start transaction
def test_create_organization_invalid_name():

    uow_factory_calls = []

    def unit_of_work_factory():

        uow_factory_calls.append(True)

        return FakeUnitOfWork()

    use_case = CreateOrganization(
        unit_of_work_factory=unit_of_work_factory,
    )

    with pytest.raises(ValueError):
        use_case.execute(
            create_input("   "),
            owner_user_id=uuid4(),
        )

    assert uow_factory_calls == []
