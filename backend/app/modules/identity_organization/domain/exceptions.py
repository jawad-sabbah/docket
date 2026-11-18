class PasswordPolicyError(ValueError):
    pass


class InvalidEmailAddressError(ValueError):
    pass


class InvalidFullNameError(ValueError):
    pass


class EmailAlreadyRegisteredError(ValueError):
    pass


class InvalidVerificationTokenError(ValueError):
    pass
