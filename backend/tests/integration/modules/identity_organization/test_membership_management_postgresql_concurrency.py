import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.orm import sessionmaker

from app.infrastructure.database.base import Base
from app.modules.identity_organization.application.exceptions import (
    InvalidOrganizationContextError,
)
from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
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

# ============================================================
# POSTGRESQL DATABASE FIXTURE
# ============================================================


@pytest.fixture
def postgres_session_factory():

    database_url = os.getenv("TEST_POSTGRESQL_URL")

    if not database_url:
        pytest.skip("TEST_POSTGRESQL_URL is not configured.")

    admin_engine = create_engine(database_url)

    schema_name = f"doc29_test_{uuid4().hex}"

    engine = None

    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema_name}"'))

        engine = create_engine(database_url)

        @event.listens_for(engine, "connect")
        def set_test_search_path(
            dbapi_connection,
            connection_record,
        ):

            cursor = dbapi_connection.cursor()

            cursor.execute(f'SET search_path TO "{schema_name}"')

            cursor.close()

        Base.metadata.create_all(
            engine,
            tables=[
                UserModel.__table__,
                OrganizationModel.__table__,
                MembershipModel.__table__,
            ],
        )

        TestSessionLocal = sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )

        yield TestSessionLocal

    finally:
        if engine is not None:
            engine.dispose()

        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE'))

        admin_engine.dispose()


# ============================================================
# TEST DATA
# ============================================================


def create_two_owners(db_session_factory):

    now = datetime.now(timezone.utc)

    organization_id = uuid4()

    owner_a_id = uuid4()
    owner_b_id = uuid4()

    membership_a_id = uuid4()
    membership_b_id = uuid4()

    with db_session_factory() as session:
        organization = OrganizationModel(
            id=organization_id,
            name="Concurrency Test Organization",
            slug=f"concurrency-{uuid4().hex[:12]}",
            status="active",
            created_at=now,
            updated_at=now,
        )

        owner_a = UserModel(
            id=owner_a_id,
            full_name="Owner A",
            email=f"{uuid4().hex}@example.com",
            password_hash="test-password",
            is_active=True,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )

        owner_b = UserModel(
            id=owner_b_id,
            full_name="Owner B",
            email=f"{uuid4().hex}@example.com",
            password_hash="test-password",
            is_active=True,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )

        session.add(organization)

        session.add_all([owner_a, owner_b])

        session.flush()

        membership_a = MembershipModel(
            id=membership_a_id,
            user_id=owner_a_id,
            organization_id=organization_id,
            role=MembershipRole.OWNER.value,
            status="active",
            created_at=now,
            updated_at=now,
        )

        membership_b = MembershipModel(
            id=membership_b_id,
            user_id=owner_b_id,
            organization_id=organization_id,
            role=MembershipRole.OWNER.value,
            status="active",
            created_at=now,
            updated_at=now,
        )

        session.add_all(
            [
                membership_a,
                membership_b,
            ]
        )

        session.commit()

    return {
        "organization_id": organization_id,
        "owner_a_id": owner_a_id,
        "owner_b_id": owner_b_id,
        "membership_a_id": membership_a_id,
        "membership_b_id": membership_b_id,
    }


# ============================================================
# TEST: CONCURRENT OWNER REMOVAL
# ============================================================


def test_concurrent_owner_removal_preserves_one_active_owner(
    postgres_session_factory,
):

    data = create_two_owners(postgres_session_factory)

    barrier = Barrier(2)

    def remove_member(
        actor_user_id,
        actor_membership_id,
        target_membership_id,
    ):

        context = OrganizationContext(
            user_id=actor_user_id,
            organization_id=data["organization_id"],
            membership_id=actor_membership_id,
            role=MembershipRole.OWNER,
        )

        def uow_factory():

            return SQLAlchemyUnitOfWork(
                session_factory=postgres_session_factory,
            )

        use_case = RemoveOrganizationMember(
            unit_of_work_factory=uow_factory,
            permission_checker=CheckPermission(
                authorization_service=AuthorizationService(),
            ),
        )

        barrier.wait(timeout=15)

        try:
            use_case.execute(
                membership_id=target_membership_id,
                context=context,
                now=datetime.now(timezone.utc),
            )

            return "success"

        except InvalidOrganizationContextError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_a = executor.submit(
            remove_member,
            data["owner_a_id"],
            data["membership_a_id"],
            data["membership_b_id"],
        )

        future_b = executor.submit(
            remove_member,
            data["owner_b_id"],
            data["membership_b_id"],
            data["membership_a_id"],
        )

        results = [
            future_a.result(timeout=30),
            future_b.result(timeout=30),
        ]

    # Exactly one operation must succeed.
    assert results.count("success") == 1

    assert results.count("rejected") == 1

    # Verify the organization still has one active Owner.
    with postgres_session_factory() as session:
        active_owner_count = session.scalar(
            select(func.count())
            .select_from(MembershipModel)
            .where(
                MembershipModel.organization_id == data["organization_id"],
                MembershipModel.role == MembershipRole.OWNER.value,
                MembershipModel.status == "active",
            )
        )

        assert active_owner_count == 1

        active_memberships = session.scalars(
            select(MembershipModel).where(
                MembershipModel.organization_id == data["organization_id"],
                MembershipModel.status == "active",
            )
        ).all()

        assert len(active_memberships) == 1

        assert active_memberships[0].role == (MembershipRole.OWNER.value)
