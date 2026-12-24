from collections.abc import Callable

from sqlalchemy.orm import Session

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.database.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWorkBase,
)
from app.modules.identity_organization.domain.repositories.auth_session_repository import (
    AuthSessionRepository,
)
from app.modules.identity_organization.domain.repositories.email_verification_token_repository import (
    EmailVerificationTokenRepository,
)
from app.modules.identity_organization.domain.repositories.invitation_repository import (
    InvitationRepository,
)
from app.modules.identity_organization.domain.repositories.membership_repository import (
    MembershipRepository,
)
from app.modules.identity_organization.domain.repositories.organization_repository import (
    OrganizationRepository,
)
from app.modules.identity_organization.domain.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from app.modules.identity_organization.domain.repositories.user_repository import (
    UserRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_auth_session_repository import (
    SQLAlchemyAuthSessionRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_email_verification_token_repository import (
    SQLAlchemyEmailVerificationTokenRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_invitation_repository import (
    SQLAlchemyInvitationRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_membership_repository import (
    SQLAlchemyMembershipRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_organization_repository import (
    SQLAlchemyOrganizationRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_password_reset_token_repository import (
    SQLAlchemyPasswordResetTokenRepository,
)
from app.modules.identity_organization.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)


class SQLAlchemyUnitOfWork(SQLAlchemyUnitOfWorkBase):
    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        super().__init__(session_factory=session_factory)

        self.users: UserRepository
        self.email_verification_tokens: EmailVerificationTokenRepository
        self.auth_session: AuthSessionRepository
        self.password_reset_tokens: PasswordResetTokenRepository
        self.organizations: OrganizationRepository
        self.memberships: MembershipRepository
        self.invitations: InvitationRepository

    def _initialize_repositories(self) -> None:

        assert self._session is not None

        self.users = SQLAlchemyUserRepository(self._session)

        self.email_verification_tokens = SQLAlchemyEmailVerificationTokenRepository(
            self._session
        )

        self.auth_session = SQLAlchemyAuthSessionRepository(self._session)

        self.password_reset_tokens = SQLAlchemyPasswordResetTokenRepository(
            self._session
        )

        self.organizations = SQLAlchemyOrganizationRepository(self._session)

        self.memberships = SQLAlchemyMembershipRepository(self._session)

        self.invitations = SQLAlchemyInvitationRepository(self._session)
