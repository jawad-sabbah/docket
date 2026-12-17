from uuid import UUID


class EmailDeliveryError(RuntimeError):
    pass


class InvalidAccessTokenError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass


class InvalidPasswordResetTokenError(Exception):
    pass


class OrganizationSlugUnavailableError(Exception):
    pass


class InvalidOrganizationContextError(Exception):
    pass


class InvitationPermissionDeniedError(Exception):
    pass


class ActiveOrganizationMembershipError(Exception):
    """Raised when the invited user is already an active member."""


class PendingInvitationAlreadyExistsError(Exception):
    """Raised when an unexpired pending invitation already exists."""


#  this form carries the error of what invite id has fallen
class InvitationEmailDeliveryError(EmailDeliveryError):
    def __init__(self, invitation_id: UUID):
        self.invitation_id = invitation_id

        super().__init__("Invitation was created, but email delivery failed.")


class InvitationEmailMismatchError(Exception):
    """Raised when the authenticated user's email differs from the invited email."""


class InvitationOrganizationUnavailableError(Exception):
    """Raised when the invitation's organization is unavailable."""


class MembershipPermissionDeniedError(Exception):
    """Raised when the actor cannot modify organization member roles."""


class ResourcePermissionDeniedError(Exception):
    """Raised when a member cannot perform a resource action."""


class ResourceNotFoundError(Exception):
    """Raised when a resource is missing or inaccessible."""
