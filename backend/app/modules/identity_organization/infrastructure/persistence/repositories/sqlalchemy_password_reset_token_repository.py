from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken as DomainPasswordResetToken,
)
from app.modules.identity_organization.infrastructure.persistence.models.password_reset_token_model import (
    PasswordResetToken as PasswordResetTokenModel,
)


class SQLAlchemyPasswordResetTokenRepository:
    def __init__(self, session: Session):
        self._session = session

    # Convert SQLAlchemy model into Domain entity
    @staticmethod
    def _to_domain(
        model: PasswordResetTokenModel,
    ) -> DomainPasswordResetToken:

        return DomainPasswordResetToken(
            id=model.id,
            user_id=model.user_id,
            token_hash=model.token_hash,
            expires_at=model.expires_at,
            created_at=model.created_at,
            used_at=model.used_at,
            revoked_at=model.revoked_at,
        )

    # 1. Save a new password reset token
    def save(
        self,
        token: DomainPasswordResetToken,
    ) -> None:

        token_model = PasswordResetTokenModel(
            id=token.id,
            user_id=token.user_id,
            token_hash=token.token_hash,
            expires_at=token.expires_at,
            created_at=token.created_at,
            used_at=token.used_at,
            revoked_at=token.revoked_at,
        )

        self._session.add(token_model)
        self._session.flush()

    # Find a reset token without locking or modifying its database row.
    def get_by_token_hash(
        self,
        token_hash: str,
    ) -> DomainPasswordResetToken | None:

        statement = select(PasswordResetTokenModel).where(
            PasswordResetTokenModel.token_hash == token_hash
        )

        token_model = self._session.scalar(statement)

        if token_model is None:
            return None

        return self._to_domain(token_model)

    # 2. Find token by hash with row locking
    def get_by_token_hash_for_update(
        self,
        token_hash: str,
    ) -> DomainPasswordResetToken | None:

        statement = (
            select(PasswordResetTokenModel)
            .where(PasswordResetTokenModel.token_hash == token_hash)
            .with_for_update()
        )

        token_model = self._session.scalar(statement)

        if token_model is None:
            return None

        return self._to_domain(token_model)

    # 3. Revoke previous unused tokens belonging to a user
    def revoke_unused_for_user(
        self,
        user_id: UUID,
        revoked_at: datetime,
    ) -> None:

        statement = (
            update(PasswordResetTokenModel)
            .where(
                PasswordResetTokenModel.user_id == user_id,
                PasswordResetTokenModel.used_at.is_(None),
                PasswordResetTokenModel.revoked_at.is_(None),
            )
            .values(
                revoked_at=revoked_at,
            )
        )

        self._session.execute(statement)
        self._session.flush()

    # 4. Update an existing password reset token
    def update(
        self,
        token: DomainPasswordResetToken,
    ) -> None:

        token_model = self._session.get(
            PasswordResetTokenModel,
            token.id,
        )

        if token_model is None:
            raise LookupError("Password reset token not found.")

        token_model.used_at = token.used_at
        token_model.revoked_at = token.revoked_at

        self._session.flush()
