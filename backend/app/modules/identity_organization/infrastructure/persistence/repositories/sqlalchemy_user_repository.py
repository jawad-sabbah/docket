from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.user import (
    User as DomainUser,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.infrastructure.persistence.models.user_model import (
    User as UserModel,
)


class SQLAlchemyUserRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(self, user: DomainUser) -> None:

        user_model = UserModel(
            id=user.id,
            full_name=user.full_name,
            email=user.email.value,
            password_hash=user.password_hash,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at,
            email_verified_at=user.email_verified_at,
        )

        self._session.add(user_model)
        self._session.flush()

    def get_by_email(
        self,
        email: EmailAddress,
    ) -> DomainUser | None:

        statement = select(UserModel).where(UserModel.email == email.value)

        user_model = self._session.scalar(statement)

        if user_model is None:
            return None

        return DomainUser(
            id=user_model.id,
            full_name=user_model.full_name,
            email=EmailAddress(user_model.email),
            password_hash=user_model.password_hash,
            is_active=user_model.is_active,
            created_at=user_model.created_at,
            updated_at=user_model.updated_at,
            email_verified_at=user_model.email_verified_at,
        )

    def get_by_id(self, user_id: UUID) -> DomainUser | None:

        statement = select(UserModel).where(UserModel.id == user_id)

        user_model = self._session.scalar(statement)

        if user_model is None:
            return None

        return DomainUser(
            id=user_model.id,
            full_name=user_model.full_name,
            email=EmailAddress(user_model.email),
            password_hash=user_model.password_hash,
            is_active=user_model.is_active,
            created_at=user_model.created_at,
            updated_at=user_model.updated_at,
            email_verified_at=user_model.email_verified_at,
        )

    def update(self, user: DomainUser) -> None:

        user_model = self._session.get(
            UserModel,
            user.id,
        )

        if user_model is None:
            raise LookupError("User not found.")

        user_model.full_name = user.full_name
        user_model.email = user.email.value
        user_model.password_hash = user.password_hash
        user_model.is_active = user.is_active
        user_model.updated_at = user.updated_at
        user_model.email_verified_at = user.email_verified_at

        self._session.flush()

    def get_by_ids(
        self,
        user_ids: Sequence[UUID],
    ) -> list[DomainUser]:

        if not user_ids:
            return []

        statement = (
            select(UserModel).where(UserModel.id.in_(user_ids)).order_by(UserModel.id)
        )

        user_models = self._session.scalars(statement).all()

        return [
            DomainUser(
                id=user_model.id,
                full_name=user_model.full_name,
                email=EmailAddress(user_model.email),
                password_hash=user_model.password_hash,
                is_active=user_model.is_active,
                created_at=user_model.created_at,
                updated_at=user_model.updated_at,
                email_verified_at=user_model.email_verified_at,
            )
            for user_model in user_models
        ]
