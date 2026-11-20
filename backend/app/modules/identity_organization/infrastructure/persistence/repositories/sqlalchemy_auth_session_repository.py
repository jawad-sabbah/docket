import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.identity_organization.domain.entities.auth_session import (
    AuthSession as DomainAuthSession,
)
from app.modules.identity_organization.infrastructure.persistence.models.auth_session_model import (
    AuthSession as AuthSessionModel,
)


class SQLAlchemyAuthSessionRepository:
    def __init__(self, session: Session):
        self._session = session

    # Convert SQLAlchemy model into Domain entity
    @staticmethod
    def _to_domain(
        model: AuthSessionModel,
    ) -> DomainAuthSession:

        return DomainAuthSession(
            id=model.id,
            user_id=model.user_id,
            refresh_token_hash=model.refresh_token_hash,
            expires_at=model.expires_at,
            created_at=model.created_at,
            user_agent=model.user_agent,
            ip_address=model.ip_address,
            last_used_at=model.last_used_at,
            revoked_at=model.revoked_at,
        )

    # 1. Save a new session
    def save(
        self,
        session: DomainAuthSession,
    ) -> None:

        session_model = AuthSessionModel(
            id=session.id,
            user_id=session.user_id,
            refresh_token_hash=session.refresh_token_hash,
            expires_at=session.expires_at,
            created_at=session.created_at,
            user_agent=session.user_agent,
            ip_address=session.ip_address,
            last_used_at=session.last_used_at,
            revoked_at=session.revoked_at,
        )

        self._session.add(session_model)
        self._session.flush()

    # 2. Get session by ID
    def get_by_id(
        self,
        session_id: UUID,
    ) -> DomainAuthSession | None:

        statement = select(AuthSessionModel).where(AuthSessionModel.id == session_id)

        session_model = self._session.scalar(statement)

        if session_model is None:
            return None

        return self._to_domain(session_model)

    # 3. Get session by ID with row locking
    def get_by_id_for_update(
        self,
        session_id: UUID,
    ) -> DomainAuthSession | None:

        statement = (
            select(AuthSessionModel)
            .where(AuthSessionModel.id == session_id)
            .with_for_update()
        )

        session_model = self._session.scalar(statement)

        if session_model is None:
            return None

        return self._to_domain(session_model)

    # 4. Get session by refresh token hash with row locking
    def get_by_refresh_token_hash_for_update(
        self,
        token_hash: str,
    ) -> DomainAuthSession | None:

        statement = (
            select(AuthSessionModel)
            .where(AuthSessionModel.refresh_token_hash == token_hash)
            .with_for_update()
        )

        session_model = self._session.scalar(statement)

        if session_model is None:
            return None

        return self._to_domain(session_model)

    # 5. Update an existing session
    def update(
        self,
        session: DomainAuthSession,
    ) -> None:

        session_model = self._session.get(
            AuthSessionModel,
            session.id,
        )

        if session_model is None:
            raise LookupError("Authentication session not found.")

        session_model.refresh_token_hash = session.refresh_token_hash
        session_model.expires_at = session.expires_at
        session_model.user_agent = session.user_agent
        session_model.ip_address = session.ip_address
        session_model.last_used_at = session.last_used_at
        session_model.revoked_at = session.revoked_at

        self._session.flush()

     # 6. Revoke all the user session
    def revoke_all_for_user(
            self,
            user_id: UUID,
            revoked_at: datetime,
        ) -> None:

            statement = (
                update(AuthSessionModel)
                .where(
                    AuthSessionModel.user_id == user_id,
                    AuthSessionModel.revoked_at.is_(None),
                )
                .values(
                    revoked_at=revoked_at,
                )
            )

            self._session.execute(statement)
            self._session.flush()    
