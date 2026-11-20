from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

# 1. Responsibilities
# Input DTO carry the data from Presentation layer to Application layer
# Output DTO return the data from Application layer to  Presentation layer


@dataclass(frozen=True)
class RegisterUserInput:
    full_name: str
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class RegisterUserOutput:
    id: UUID
    full_name: str
    email: str
    is_active: bool
    email_verified_at: datetime | None
    verification_email_sent: bool


@dataclass(frozen=True)
class LoginUserInput:
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class LoginUserOutput:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)

    expires_in: int

    user_id: UUID
    full_name: str
    email: str


@dataclass(frozen=True)
class VerifyEmailInput:
    token: str = field(repr=False)  # False because token is secret


@dataclass(frozen=True)
class VerifyEmailOutput:
    user_id: UUID
    email: str
    email_verified_at: datetime


@dataclass(frozen=True)
class ResendVerificationEmailInput:
    email: str


@dataclass(frozen=True)
class ResendVerificationEmailOutput:
    message: str


@dataclass(frozen=True)
class RefreshAccessTokenInput:
    refresh_token: str = field(repr=False)


@dataclass(frozen=True)
class RefreshAccessTokenOutput:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)

    expires_in: int
    refresh_token_expires_in: int


@dataclass(frozen=True)
class LogoutUserInput:
    refresh_token: str = field(repr=False)


@dataclass(frozen=True)
class AuthenticateUserInput:
    access_token: str = field(repr=False)


@dataclass(frozen=True)
class AuthenticateUserOutput:
    user_id: UUID
    session_id: UUID
    full_name: str
    email: str


@dataclass(frozen=True)
class ForgotPasswordInput:
    email: str


@dataclass(frozen=True)
class ForgotPasswordOutput:
    message: str


@dataclass(frozen=True)
class ResetPasswordInput:
    token: str = field(repr=False)
    new_password: str = field(repr=False)


@dataclass(frozen=True)
class ResetPasswordOutput:
    message: str
