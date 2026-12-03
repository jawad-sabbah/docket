from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.invitation import (
    Invitation as DomainInvitation,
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


class SQLAlchemyInvitationRepository:
    def __init__(self, session: Session):
        self._session = session

    # --------------------------------------------------------
    # Convert SQLAlchemy model into Domain entity
    # --------------------------------------------------------

    @staticmethod
    def _to_domain(
        model: InvitationModel,
    ) -> DomainInvitation:

        return DomainInvitation(
            id=model.id,
            organization_id=model.organization_id,
            invited_email=EmailAddress(model.invited_email),
            invited_by_membership_id=model.invited_by_membership_id,
            assigned_role=MembershipRole(model.assigned_role),
            token_hash=model.token_hash,
            status=InvitationStatus(model.status),
            expires_at=model.expires_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            accepted_at=model.accepted_at,
            revoked_at=model.revoked_at,
            expired_at=model.expired_at,
        )

    # --------------------------------------------------------
    # 1. Add a new invitation
    # --------------------------------------------------------

    def add(
        self,
        invitation: DomainInvitation,
    ) -> None:

        model = InvitationModel(
            id=invitation.id,
            organization_id=invitation.organization_id,
            invited_email=invitation.invited_email.value,
            invited_by_membership_id=invitation.invited_by_membership_id,
            assigned_role=invitation.assigned_role.value,
            token_hash=invitation.token_hash,
            status=invitation.status.value,
            expires_at=invitation.expires_at,
            accepted_at=invitation.accepted_at,
            revoked_at=invitation.revoked_at,
            expired_at=invitation.expired_at,
            created_at=invitation.created_at,
            updated_at=invitation.updated_at,
        )

        self._session.add(model)
        self._session.flush()

    # --------------------------------------------------------
    # 2. Get invitation by ID
    # --------------------------------------------------------

    def get_by_id(
        self,
        invitation_id: UUID,
    ) -> DomainInvitation | None:

        statement = select(InvitationModel).where(InvitationModel.id == invitation_id)

        model = self._session.scalar(statement)

        if model is None:
            return None

        return self._to_domain(model)

    # --------------------------------------------------------
    # 3. Get invitation by ID with row locking
    # --------------------------------------------------------

    def get_by_id_for_update(
        self,
        invitation_id: UUID,
    ) -> DomainInvitation | None:

        statement = (
            select(InvitationModel)
            .where(InvitationModel.id == invitation_id)
            .with_for_update()
        )

        model = self._session.scalar(statement)

        if model is None:
            return None

        return self._to_domain(model)

    # --------------------------------------------------------
    # 4. Get invitation by token hash
    # --------------------------------------------------------

    def get_by_token_hash(
        self,
        token_hash: str,
    ) -> DomainInvitation | None:

        statement = select(InvitationModel).where(
            InvitationModel.token_hash == token_hash
        )

        model = self._session.scalar(statement)

        if model is None:
            return None

        return self._to_domain(model)

    # --------------------------------------------------------
    # 5. Get invitation by token hash with row locking
    # --------------------------------------------------------

    def get_by_token_hash_for_update(
        self,
        token_hash: str,
    ) -> DomainInvitation | None:

        statement = (
            select(InvitationModel)
            .where(InvitationModel.token_hash == token_hash)
            .with_for_update()
        )

        model = self._session.scalar(statement)

        if model is None:
            return None

        return self._to_domain(model)

    # --------------------------------------------------------
    # 6. Get pending invitations by email and organization
    # --------------------------------------------------------

    def get_pending_by_email_and_organization(
        self,
        invited_email: EmailAddress,
        organization_id: UUID,
        now: datetime,
    ) -> list[DomainInvitation]:

        statement = (
            select(InvitationModel)
            .where(
                InvitationModel.invited_email == invited_email.value,
                InvitationModel.organization_id == organization_id,
                InvitationModel.status == InvitationStatus.PENDING.value,
                InvitationModel.expires_at > now,
            )
            .order_by(
                InvitationModel.created_at,
                InvitationModel.id,
            )
        )

        models = self._session.scalars(statement).all()

        return [self._to_domain(model) for model in models]

    def get_by_id_for_organization_for_update(
        self,
        invitation_id: UUID,
        organization_id: UUID,
    ) -> DomainInvitation | None:

        statement = (
            select(InvitationModel)
            .where(
                InvitationModel.id == invitation_id,
                InvitationModel.organization_id == organization_id,
            )
            .with_for_update()
        )

        model = self._session.scalar(statement)

        if model is None:
            return None

        return self._to_domain(model)

    # --------------------------------------------------------
    # 7. Update an existing invitation
    # --------------------------------------------------------

    def update(
        self,
        invitation: DomainInvitation,
    ) -> None:

        model = self._session.get(
            InvitationModel,
            invitation.id,
        )

        if model is None:
            raise LookupError("Invitation not found.")

        model.token_hash = invitation.token_hash
        model.status = invitation.status.value
        model.expires_at = invitation.expires_at
        model.accepted_at = invitation.accepted_at
        model.revoked_at = invitation.revoked_at
        model.expired_at = invitation.expired_at
        model.updated_at = invitation.updated_at

        self._session.flush()
