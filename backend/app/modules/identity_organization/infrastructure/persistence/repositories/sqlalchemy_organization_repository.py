from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.organization import (
    Organization as DomainOrganization,
)
from app.modules.identity_organization.infrastructure.persistence.models.organization_model import (
    Organization as OrganizationModel,
)


class SQLAlchemyOrganizationRepository:
    def __init__(self, session: Session):
        self._session = session

    # 1. Save organization
    def save(self, organization: DomainOrganization) -> None:

        organization_model = OrganizationModel(
            id=organization.id,
            name=organization.name,
            slug=organization.slug,
            status=organization.status,
            created_at=organization.created_at,
            updated_at=organization.updated_at,
        )

        self._session.add(organization_model)
        self._session.flush()

    # 2. Get organization by ID
    def get_by_id(
        self,
        organization_id: UUID,
    ) -> DomainOrganization | None:

        statement = select(OrganizationModel).where(
            OrganizationModel.id == organization_id
        )

        organization_model = self._session.scalar(statement)

        if organization_model is None:
            return None

        return DomainOrganization(
            id=organization_model.id,
            name=organization_model.name,
            slug=organization_model.slug,
            status=organization_model.status,
            created_at=organization_model.created_at,
            updated_at=organization_model.updated_at,
        )

    # 3. Get organization by slug
    def get_by_slug(
        self,
        slug: str,
    ) -> DomainOrganization | None:

        statement = select(OrganizationModel).where(OrganizationModel.slug == slug)

        organization_model = self._session.scalar(statement)

        if organization_model is None:
            return None

        return DomainOrganization(
            id=organization_model.id,
            name=organization_model.name,
            slug=organization_model.slug,
            status=organization_model.status,
            created_at=organization_model.created_at,
            updated_at=organization_model.updated_at,
        )

    def get_by_id_for_update(
        self,
        organization_id: UUID,
    ) -> DomainOrganization | None:

        statement = (
            select(OrganizationModel)
            .where(OrganizationModel.id == organization_id)
            .with_for_update()
        )

        organization_model = self._session.scalar(statement)

        if organization_model is None:
            return None

        return DomainOrganization(
            id=organization_model.id,
            name=organization_model.name,
            slug=organization_model.slug,
            status=organization_model.status,
            created_at=organization_model.created_at,
            updated_at=organization_model.updated_at,
        )
