from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.membership import (
    Membership as DomainMembership,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.infrastructure.persistence.models.membership_model import (
    Membership as MembershipModel,
)


class SQLAlchemyMembershipRepository:
    def __init__(self, session: Session):
        self._session = session

    # Convert SQLAlchemy model into Domain entity
    @staticmethod
    def _to_domain(
        membership_model: MembershipModel,
    ) -> DomainMembership:

        return DomainMembership(
            id=membership_model.id,
            user_id=membership_model.user_id,
            organization_id=membership_model.organization_id,
            role=MembershipRole(membership_model.role),
            status=membership_model.status,
            created_at=membership_model.created_at,
            updated_at=membership_model.updated_at,
        )

    # 1. Save membership
    def save(
        self,
        membership: DomainMembership,
    ) -> None:

        membership_model = MembershipModel(
            id=membership.id,
            user_id=membership.user_id,
            organization_id=membership.organization_id,
            role=membership.role.value,
            status=membership.status,
            created_at=membership.created_at,
            updated_at=membership.updated_at,
        )

        self._session.add(membership_model)
        self._session.flush()

    # 2. Update existing membership
    def update(
        self,
        membership: DomainMembership,
    ) -> None:

        self.update_for_organization(
            membership=membership,
            organization_id=membership.organization_id,
        )

    # 3. Get membership by ID within an organization
    def get_by_id_for_organization(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> DomainMembership | None:

        statement = select(MembershipModel).where(
            MembershipModel.id == membership_id,
            MembershipModel.organization_id == organization_id,
        )

        membership_model = self._session.scalar(statement)

        if membership_model is None:
            return None

        return self._to_domain(membership_model)

    # 4. Get membership by ID within an organization with row locking
    def get_by_id_for_update(
        self,
        membership_id: UUID,
        organization_id: UUID,
    ) -> DomainMembership | None:

        statement = (
            select(MembershipModel)
            .where(
                MembershipModel.id == membership_id,
                MembershipModel.organization_id == organization_id,
            )
            .with_for_update()
        )

        membership_model = self._session.scalar(statement)

        if membership_model is None:
            return None

        return self._to_domain(membership_model)

    # 5. Get membership by user and organization
    def get_by_user_and_organization(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> DomainMembership | None:

        statement = select(MembershipModel).where(
            MembershipModel.user_id == user_id,
            MembershipModel.organization_id == organization_id,
        )

        membership_model = self._session.scalar(statement)

        if membership_model is None:
            return None

        return self._to_domain(membership_model)

    # 6. Get all memberships belonging to a user
    def get_all_by_user(
        self,
        user_id: UUID,
    ) -> list[DomainMembership]:

        statement = (
            select(MembershipModel)
            .where(MembershipModel.user_id == user_id)
            .order_by(
                MembershipModel.created_at,
                MembershipModel.id,
            )
        )

        membership_models = self._session.scalars(statement).all()

        return [
            self._to_domain(membership_model) for membership_model in membership_models
        ]

    # 7. Get all memberships within an organization
    def get_all_by_organization(
        self,
        organization_id: UUID,
    ) -> list[DomainMembership]:

        statement = (
            select(MembershipModel)
            .where(MembershipModel.organization_id == organization_id)
            .order_by(
                MembershipModel.created_at,
                MembershipModel.id,
            )
        )

        membership_models = self._session.scalars(statement).all()

        return [
            self._to_domain(membership_model) for membership_model in membership_models
        ]

    # 8. Get paginated memberships within an organization
    def get_page_by_organization(
        self,
        organization_id: UUID,
        offset: int,
        limit: int,
    ) -> list[DomainMembership]:

        statement = (
            select(MembershipModel)
            .where(MembershipModel.organization_id == organization_id)
            .order_by(
                MembershipModel.created_at,
                MembershipModel.id,
            )
            .offset(offset)
            .limit(limit)
        )

        membership_models = self._session.scalars(statement).all()

        return [
            self._to_domain(membership_model) for membership_model in membership_models
        ]

    # 9. Count memberships within an organization
    def count_by_organization(
        self,
        organization_id: UUID,
    ) -> int:

        statement = (
            select(func.count())
            .select_from(MembershipModel)
            .where(MembershipModel.organization_id == organization_id)
        )

        return self._session.scalar(statement) or 0

    # 10. Get multiple memberships within one organization
    def get_by_ids_for_organization(
        self,
        membership_ids: Sequence[UUID],
        organization_id: UUID,
    ) -> list[DomainMembership]:

        if not membership_ids:
            return []

        statement = (
            select(MembershipModel)
            .where(
                MembershipModel.id.in_(membership_ids),
                MembershipModel.organization_id == organization_id,
            )
            .order_by(
                MembershipModel.created_at,
                MembershipModel.id,
            )
        )

        membership_models = self._session.scalars(statement).all()

        return [
            self._to_domain(membership_model) for membership_model in membership_models
        ]

    # 11. Count active organization Owners
    def count_active_owners_by_organization(
        self,
        organization_id: UUID,
    ) -> int:

        statement = (
            select(func.count())
            .select_from(MembershipModel)
            .where(
                MembershipModel.organization_id == organization_id,
                MembershipModel.role == MembershipRole.OWNER.value,
                MembershipModel.status == "active",
            )
        )

        return self._session.scalar(statement) or 0

    # 12. Update membership within a specific organization
    def update_for_organization(
        self,
        membership: DomainMembership,
        organization_id: UUID,
    ) -> None:

        if membership.organization_id != organization_id:
            raise ValueError(
                "Membership organization does not match the requested organization."
            )

        statement = (
            select(MembershipModel)
            .where(
                MembershipModel.id == membership.id,
                MembershipModel.organization_id == organization_id,
            )
            .with_for_update()
        )

        membership_model = self._session.scalar(statement)

        if membership_model is None:
            raise LookupError("Membership not found.")

        membership_model.role = membership.role.value
        membership_model.status = membership.status
        membership_model.updated_at = membership.updated_at

        self._session.flush()
