class PasswordPolicyError(ValueError):
    pass


class InvalidEmailAddressError(ValueError):
    pass


class InvalidFullNameError(ValueError):
    pass


class EmailAlreadyRegisteredError(ValueError):
    pass


class EmailVerificationRequiredError(ValueError):
    pass


class InvalidVerificationTokenError(ValueError):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveUserError(Exception):
    pass


class EmailNotVerifiedError(Exception):
    pass


class InvitationError(Exception):
    """Base exception for invitation domain errors."""


class InvalidInvitationRoleError(InvitationError):
    pass


class InvalidInvitationStatusError(InvitationError):
    pass


class InvalidInvitationTokenHashError(InvitationError):
    pass


class InvalidInvitationExpirationError(InvitationError):
    pass


class InvitationNotPendingError(InvitationError):
    pass


class InvitationNotExpiredError(InvitationError):
    pass


class InvitationExpiredError(InvitationError):
    pass


class InvalidInvitationTokenError(InvitationError):
    pass


class InvitationNotFoundError(InvitationError):
    pass


class MembershipNotInactiveError(Exception):
    pass
