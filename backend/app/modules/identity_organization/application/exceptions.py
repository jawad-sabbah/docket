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
