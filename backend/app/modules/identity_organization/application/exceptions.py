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
