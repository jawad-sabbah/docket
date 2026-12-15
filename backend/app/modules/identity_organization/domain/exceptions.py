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


class MembershipError(Exception):
    """Base exception for membership domain errors."""


class MembershipNotInactiveError(MembershipError):
    """Raised when an active membership is reactivated."""


class MembershipNotActiveError(MembershipError):
    """Raised when an inactive or invalid membership is modified."""


class MembershipAlreadyInactiveError(MembershipError):
    """Raised when an inactive membership is removed again."""


class OwnerRoleAssignmentNotAllowedError(MembershipError):
    """
    Raised when OWNER is assigned through the generic
    member role update operation.
    """


class OrganizationOwnerModificationNotAllowedError(MembershipError):
    """
    Raised when a non-owner attempts to modify an Owner membership.
    """


class LastActiveOrganizationOwnerError(MembershipError):
    """
    Raised when an operation would leave the organization
    without an active Owner.
    """


class MembershipNotFoundError(MembershipError):
    """Raised when a membership cannot be found in the organization."""


class InvalidMembershipRoleError(MembershipError):
    """Raised when an unsupported membership role is requested."""
