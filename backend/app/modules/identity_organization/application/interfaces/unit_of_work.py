from types import TracebackType
from typing import Protocol, Self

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


class UnitOfWork(Protocol):
    users: UserRepository  # give access to user repository
    email_verification_tokens: EmailVerificationTokenRepository
    auth_session: AuthSessionRepository
    password_reset_tokens: PasswordResetTokenRepository
    organizations: OrganizationRepository
    memberships: MembershipRepository
    invitations: InvitationRepository

    def __enter__(self) -> Self:  # Starts the Unit of Work context
        ...

    def __exit__(  # Handles cleanup when leaving the context
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None:  # 	Saves the transaction permanently
        ...

    def rollback(self) -> None:  # Reverts uncommitted changes
        ...
