from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import (
    Column,
    MetaData,
    String,
    Table,
    Uuid,
    create_engine,
    select,
)
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database.base import Base
from app.modules.identity_organization.application.dto.auth_dto import (
    AuthenticateUserOutput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidAccessTokenError,
)
from app.modules.identity_organization.application.use_cases.resolve_organization_context import (
    ResolveOrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_action import (
    ResourceAction,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_ownership import (
    ResourceOwnership,
)
from app.modules.identity_organization.domain.value_objects.resource.resource_type import (
    ResourceType,
)
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api.authorization_dependencies import (
    require_resource_creation,
    require_resource_permission,
)
from app.modules.identity_organization.presentation.api.dependencies import (
    get_authenticate_user,
    get_resolve_organization_context,
)

resources = Table(
    "test_resources",
    MetaData(),
    Column(
        "resource_type",
        String(20),
        primary_key=True,
    ),
    Column(
        "resource_id",
        Uuid(as_uuid=True),
        primary_key=True,
    ),
    Column(
        "organization_id",
        Uuid(as_uuid=True),
        nullable=False,
    ),
)


class ScopedResourceReader:
    def __init__(self, session_factory):
        self.session_factory = session_factory
        self.calls = []

    def get_ownership(
        self,
        *,
        resource_type,
        resource_id,
        organization_id,
    ):

        self.calls.append((resource_type, resource_id, organization_id))

        with self.session_factory() as session:
            row = session.execute(
                select(resources).where(
                    resources.c.resource_type == resource_type.value,
                    resources.c.resource_id == resource_id,
                    resources.c.organization_id == organization_id,
                )
            ).one_or_none()

        if row is None:
            return None

        return ResourceOwnership(
            resource_type=ResourceType(row.resource_type),
            resource_id=row.resource_id,
            organization_id=row.organization_id,
        )


class FakeAuthenticateUser:
    def __init__(self, user_id):
        self.user_id = user_id

    def execute(self, data):

        if data.access_token != "test-token":
            raise InvalidAccessTokenError()

        return AuthenticateUserOutput(
            user_id=self.user_id,
            session_id=uuid4(),
            full_name="Test User",
            email="test@example.com",
        )


@pytest.fixture
def setup():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(
        engine,
        tables=[
            User.__table__,
            Organization.__table__,
            Membership.__table__,
        ],
    )

    resources.metadata.create_all(engine)

    sessions = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    user_id = uuid4()

    org_a, org_b, org_c, org_d = (uuid4() for _ in range(4))

    doc_a, doc_b, invoice_a, invoice_b = (uuid4() for _ in range(4))

    with sessions.begin() as session:
        session.add(
            User(
                id=user_id,
                full_name="Test User",
                email="test@example.com",
                password_hash="test-only",
                is_active=True,
                email_verified_at=datetime.now(timezone.utc),
            )
        )

        for organization_id in (
            org_a,
            org_b,
            org_c,
            org_d,
        ):
            session.add(
                Organization(
                    id=organization_id,
                    name="Test Organization",
                    slug=f"org-{organization_id.hex}",
                    status="active",
                )
            )

        for organization_id, role, membership_status in (
            (org_a, MembershipRole.EDITOR, "active"),
            (org_b, MembershipRole.VIEWER, "active"),
            (org_c, MembershipRole.OWNER, "inactive"),
        ):
            session.add(
                Membership(
                    user_id=user_id,
                    organization_id=organization_id,
                    role=role.value,
                    status=membership_status,
                )
            )

        session.execute(
            resources.insert(),
            [
                {
                    "resource_type": resource_type.value,
                    "resource_id": resource_id,
                    "organization_id": organization_id,
                }
                for resource_type, resource_id, organization_id in (
                    (ResourceType.DOCUMENT, doc_a, org_a),
                    (ResourceType.DOCUMENT, doc_b, org_b),
                    (ResourceType.INVOICE, invoice_a, org_a),
                    (ResourceType.INVOICE, invoice_b, org_b),
                )
            ],
        )

    reader = ScopedResourceReader(sessions)

    application = FastAPI()

    application.dependency_overrides[get_authenticate_user] = lambda: (
        FakeAuthenticateUser(user_id)
    )

    application.dependency_overrides[get_resolve_organization_context] = lambda: (
        ResolveOrganizationContext(
            unit_of_work_factory=lambda: SQLAlchemyUnitOfWork(
                session_factory=sessions,
            ),
        )
    )

    def provide_reader():
        return reader

    @application.get("/documents/{resource_id}")
    def view_document(
        authorized: ResourceOwnership = Depends(
            require_resource_permission(
                ResourceType.DOCUMENT,
                ResourceAction.VIEW,
                ownership_reader_provider=provide_reader,
            )
        ),
    ):
        return {
            "resource_id": str(authorized.resource_id),
        }

    @application.patch("/documents/{resource_id}")
    def update_document(
        authorized: ResourceOwnership = Depends(
            require_resource_permission(
                ResourceType.DOCUMENT,
                ResourceAction.UPDATE,
                ownership_reader_provider=provide_reader,
            )
        ),
    ):
        return {
            "resource_id": str(authorized.resource_id),
        }

    @application.post("/invoices/{resource_id}/verify")
    def verify_invoice(
        authorized: ResourceOwnership = Depends(
            require_resource_permission(
                ResourceType.INVOICE,
                ResourceAction.VERIFY,
                ownership_reader_provider=provide_reader,
            )
        ),
    ):
        return {
            "resource_id": str(authorized.resource_id),
        }

    @application.post("/documents")
    def create_document(
        context: OrganizationContext = Depends(
            require_resource_creation(
                ResourceType.DOCUMENT,
            )
        ),
    ):
        return {
            "organization_id": str(context.organization_id),
        }

    try:
        with TestClient(application) as client:
            yield (
                client,
                reader,
                (org_a, org_b, org_c, org_d),
                (doc_a, doc_b, invoice_a, invoice_b),
            )

    finally:
        engine.dispose()


def headers(organization_id):

    return {
        "Authorization": "Bearer test-token",
        "X-Organization-ID": str(organization_id),
    }


def test_cross_tenant_isolation(setup):

    (
        client,
        reader,
        (org_a, org_b, _, _),
        (
            doc_a,
            doc_b,
            _,
            _,
        ),
    ) = setup

    assert (
        client.get(
            f"/documents/{doc_a}",
            headers=headers(org_a),
        ).status_code
        == 200
    )

    assert (
        client.get(
            f"/documents/{doc_b}",
            headers=headers(org_b),
        ).status_code
        == 200
    )

    cross_tenant = client.get(
        f"/documents/{doc_b}",
        headers=headers(org_a),
    )

    missing = client.get(
        f"/documents/{uuid4()}",
        headers=headers(org_a),
    )

    assert cross_tenant.status_code == 404
    assert missing.status_code == 404

    assert cross_tenant.json() == missing.json()

    assert reader.calls[-2] == (
        ResourceType.DOCUMENT,
        doc_b,
        org_a,
    )


def test_rbac_integration(setup):

    (
        client,
        reader,
        (org_a, org_b, _, _),
        (
            doc_a,
            doc_b,
            invoice_a,
            invoice_b,
        ),
    ) = setup

    assert (
        client.patch(
            f"/documents/{doc_a}",
            headers=headers(org_a),
        ).status_code
        == 200
    )

    assert (
        client.post(
            f"/invoices/{invoice_a}/verify",
            headers=headers(org_a),
        ).status_code
        == 200
    )

    number_of_calls = len(reader.calls)

    assert (
        client.patch(
            f"/documents/{doc_b}",
            headers=headers(org_b),
        ).status_code
        == 403
    )

    assert (
        client.post(
            f"/invoices/{invoice_b}/verify",
            headers=headers(org_b),
        ).status_code
        == 403
    )

    assert len(reader.calls) == number_of_calls


def test_invoice_ownership(setup):

    (
        client,
        _,
        (org_a, _, _, _),
        (
            doc_a,
            _,
            _,
            invoice_b,
        ),
    ) = setup

    cross_tenant = client.post(
        f"/invoices/{invoice_b}/verify",
        headers=headers(org_a),
    )

    wrong_type = client.post(
        f"/invoices/{doc_a}/verify",
        headers=headers(org_a),
    )

    assert cross_tenant.status_code == 404
    assert wrong_type.status_code == 404

    assert cross_tenant.json() == wrong_type.json()


def test_creation_uses_trusted_organization(setup):

    client, reader, (org_a, org_b, _, _), _ = setup

    response = client.post(
        "/documents",
        headers=headers(org_a),
        json={
            "organization_id": str(org_b),
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "organization_id": str(org_a),
    }

    assert (
        client.post(
            "/documents",
            headers=headers(org_b),
        ).status_code
        == 403
    )

    assert reader.calls == []


def test_invalid_memberships(setup):

    (
        client,
        reader,
        (_, _, org_c, org_d),
        (
            doc_a,
            _,
            _,
            _,
        ),
    ) = setup

    for organization_id in (
        org_c,
        org_d,
        uuid4(),
    ):
        response = client.get(
            f"/documents/{doc_a}",
            headers=headers(organization_id),
        )

        assert response.status_code == 403

    assert reader.calls == []


def test_authentication_required(setup):

    (
        client,
        reader,
        (org_a, _, _, _),
        (
            doc_a,
            _,
            _,
            _,
        ),
    ) = setup

    path = f"/documents/{doc_a}"

    response = client.get(
        path,
        headers={
            "X-Organization-ID": str(org_a),
        },
    )

    assert response.status_code == 401

    response = client.get(
        path,
        headers={
            "Authorization": "Bearer invalid",
            "X-Organization-ID": str(org_a),
        },
    )

    assert response.status_code == 401

    response = client.get(
        path,
        headers={
            "Authorization": "Bearer test-token",
        },
    )

    assert response.status_code == 422

    assert reader.calls == []


def test_identifier_manipulation(setup):

    (
        client,
        reader,
        (org_a, org_b, _, _),
        (
            doc_a,
            doc_b,
            _,
            _,
        ),
    ) = setup

    response = client.get(
        f"/documents/{doc_b}",
        headers=headers(org_a),
        params={
            "resource_id": str(doc_a),
            "organization_id": str(org_b),
        },
    )

    assert response.status_code == 404

    assert reader.calls == [
        (
            ResourceType.DOCUMENT,
            doc_b,
            org_a,
        )
    ]
