from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.infrastructure.persistence.models.email_verification_token_model import (
    EmailVerificationToken as EmailVerificationTokenModel,
)


class SQLAlchemyEmailVerificationTokenRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, token: EmailVerificationToken) -> None:

        token_model = EmailVerificationTokenModel(
            id=token.id,
            user_id=token.user_id,
            email=token.email.value,
            token_hash=token.token_hash,
            expires_at=token.expires_at,
            used_at=token.used_at,
            revoked_at=token.revoked_at,
            created_at=token.created_at,
        )

        self._session.add(token_model)
        self._session.flush()

    def get_by_hash_for_update(
        self,
        token_hash: str,
    ) -> EmailVerificationToken | None:

        statement = (
            select(EmailVerificationTokenModel)
            .where(EmailVerificationTokenModel.token_hash == token_hash)
            .with_for_update()
        )

        token_model = self._session.scalar(statement)

        if token_model is None:
            return None

        return EmailVerificationToken(
            id=token_model.id,
            user_id=token_model.user_id,
            email=EmailAddress(token_model.email),
            token_hash=token_model.token_hash,
            expires_at=token_model.expires_at,
            created_at=token_model.created_at,
            used_at=token_model.used_at,
            revoked_at=token_model.revoked_at,
        )

    def get_by_hash(
        self,
        token_hash: str,
    ) -> EmailVerificationToken | None:

        statement = select(EmailVerificationTokenModel).where(
            EmailVerificationTokenModel.token_hash == token_hash
        )

        token_model = self._session.scalar(statement)

        if token_model is None:
            return None

        return EmailVerificationToken(
            id=token_model.id,
            user_id=token_model.user_id,
            email=EmailAddress(token_model.email),
            token_hash=token_model.token_hash,
            expires_at=token_model.expires_at,
            created_at=token_model.created_at,
            used_at=token_model.used_at,
            revoked_at=token_model.revoked_at,
        )

    def update(self, token: EmailVerificationToken) -> None:

        token_model = self._session.get(
            EmailVerificationTokenModel,
            token.id,
        )

        if token_model is None:
            raise LookupError("Email verification token not found.")

        token_model.used_at = token.used_at
        token_model.revoked_at = token.revoked_at

        self._session.flush()

    def revoke_unused_for_user(
        self,
        user_id: UUID,
        email: EmailAddress,
        revoked_at: datetime,
    ) -> None:

        statement = (
            update(EmailVerificationTokenModel)
            .where(
                EmailVerificationTokenModel.user_id == user_id,
                EmailVerificationTokenModel.email == email.value,
                EmailVerificationTokenModel.used_at.is_(None),
                EmailVerificationTokenModel.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )

        self._session.execute(statement)
