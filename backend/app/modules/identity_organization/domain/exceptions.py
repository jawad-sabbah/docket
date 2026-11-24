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
