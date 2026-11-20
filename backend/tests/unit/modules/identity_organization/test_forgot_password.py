from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    ForgotPasswordInput,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.use_cases.forgot_password import (
    ForgotPassword,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)

GENERIC_MESSAGE = (
    "If an account with this email exists, password reset instructions will be sent."
)


# Fake User Repository
class FakeUserRepository:
    def __init__(self, user=None):

        self.user = user
        self.looked_up_emails = []

    def get_by_email(self, email):

        self.looked_up_emails.append(email)

        if self.user is None:
            return None

        if self.user.email.value == email.value:
            return self.user

        return None


# Fake Password Reset Token Repository
class FakePasswordResetTokenRepository:
    def __init__(self, should_fail=False):

        self.saved_tokens = []
        self.revoked_users = []
        self.should_fail = should_fail

    def revoke_unused_for_user(
        self,
        user_id,
        revoked_at,
    ):

        self.revoked_users.append(
            {
                "user_id": user_id,
                "revoked_at": revoked_at,
            }
        )

    def save(self, token):

        if self.should_fail:
            raise RuntimeError("Database save failed.")

        self.saved_tokens.append(token)


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(self, user, should_save_fail=False):

        self.users = FakeUserRepository(user)

        self.password_reset_tokens = FakePasswordResetTokenRepository(
            should_fail=should_save_fail,
        )

        self.committed = False
        self.rolled_back = False
        self.exited = False

        self.events = []

    def __enter__(self):

        self.events.append("enter")

        return self

    def __exit__(self, exc_type, exc_value, traceback):

        self.exited = True
        self.events.append("exit")

        if not self.committed:
            self.rollback()

        return False

    def commit(self):

        self.committed = True
        self.events.append("commit")

    def rollback(self):

        self.rolled_back = True
        self.events.append("rollback")


# Fake Token Service
class FakeTokenService:
    def __init__(
        self,
        raw_token="raw-password-reset-token",
        generate_error=None,
        hash_error=None,
    ):

        self.raw_token = raw_token
        self.generate_error = generate_error
        self.hash_error = hash_error

        self.generated_tokens = []
        self.hashed_tokens = []

    def generate_token(self):

        if self.generate_error is not None:
            raise self.generate_error

        self.generated_tokens.append(self.raw_token)

        return self.raw_token

    def hash_token(self, token):

        if self.hash_error is not None:
            raise self.hash_error

        self.hashed_tokens.append(token)

        return f"hashed::{token}"


# Fake Email Sender
class FakeEmailSender:
    def __init__(
        self,
        events=None,
        unit_of_work=None,
        should_fail=False,
    ):

        self.events = events if events is not None else []
        self.unit_of_work = unit_of_work

        self.should_fail = should_fail
        self.sent_emails = []

        self.transaction_was_closed = None

    def send_password_reset_email(
        self,
        recipient,
        reset_url,
    ):

        self.events.append("email")

        if self.unit_of_work is not None:
            self.transaction_was_closed = (
                self.unit_of_work.exited and self.unit_of_work.committed
            )

        self.sent_emails.append(
            {
                "recipient": recipient,
                "reset_url": reset_url,
            }
        )

        if self.should_fail:
            raise EmailDeliveryError("Failed to send password reset email.")


# Helper: Create User
def create_user():

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="argon2-hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=now,
    )


# Test Setup
def create_test_setup(
    user_exists=True,
    email_should_fail=False,
    database_should_fail=False,
    generate_error=None,
    hash_error=None,
    raw_token="raw-password-reset-token",
):

    user = create_user() if user_exists else None

    uow = FakeUnitOfWork(
        user,
        should_save_fail=database_should_fail,
    )

    token_service = FakeTokenService(
        raw_token=raw_token,
        generate_error=generate_error,
        hash_error=hash_error,
    )

    email_sender = FakeEmailSender(
        events=uow.events,
        unit_of_work=uow,
        should_fail=email_should_fail,
    )

    def unit_of_work_factory():
        return uow

    use_case = ForgotPassword(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        email_sender=email_sender,
        password_reset_url=("https://docket.example.com/reset-password"),
    )

    return (
        use_case,
        user,
        uow,
        token_service,
        email_sender,
    )


# TEST 1: Successful forgot password
def test_forgot_password_success():

    (
        use_case,
        user,
        uow,
        token_service,
        email_sender,
    ) = create_test_setup()

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert uow.committed is True
    assert uow.rolled_back is False
    assert uow.exited is True

    assert len(token_service.generated_tokens) == 1

    assert len(uow.password_reset_tokens.saved_tokens) == 1

    assert len(email_sender.sent_emails) == 1

    assert email_sender.sent_emails[0]["recipient"].value == (user.email.value)


# TEST 2: Unknown email returns generic response
def test_forgot_password_user_not_found():

    (
        use_case,
        _,
        uow,
        token_service,
        email_sender,
    ) = create_test_setup(
        user_exists=False,
    )

    data = ForgotPasswordInput(
        email="unknown@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert token_service.generated_tokens == []
    assert token_service.hashed_tokens == []

    assert uow.password_reset_tokens.saved_tokens == []

    assert uow.password_reset_tokens.revoked_users == []

    assert email_sender.sent_emails == []

    assert uow.committed is False


# TEST 3: Only hashed token is stored
def test_forgot_password_stores_only_token_hash():

    (
        use_case,
        _,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    token = uow.password_reset_tokens.saved_tokens[0]

    assert token.token_hash == ("hashed::raw-password-reset-token")

    assert token.token_hash != "raw-password-reset-token"


# TEST 4: Previous unused tokens are revoked
def test_forgot_password_revokes_previous_tokens():

    (
        use_case,
        user,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    assert len(uow.password_reset_tokens.revoked_users) == 1

    revocation = uow.password_reset_tokens.revoked_users[0]

    assert revocation["user_id"] == user.id

    assert revocation["revoked_at"] is not None

    token = uow.password_reset_tokens.saved_tokens[0]

    assert token.created_at == revocation["revoked_at"]


# TEST 5: Token expires after one hour
def test_forgot_password_token_expiration():

    (
        use_case,
        _,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    token = uow.password_reset_tokens.saved_tokens[0]

    assert token.expires_at == (token.created_at + timedelta(hours=1))

    assert token.used_at is None
    assert token.revoked_at is None


# TEST 6: Reset URL contains the raw token
def test_forgot_password_reset_url():

    (
        use_case,
        _,
        _,
        _,
        email_sender,
    ) = create_test_setup(
        raw_token="raw+/=reset-token",
    )

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    reset_url = email_sender.sent_emails[0]["reset_url"]

    parsed_url = urlsplit(reset_url)

    assert parsed_url.scheme == "https"

    assert parsed_url.netloc == "docket.example.com"

    assert parsed_url.path == "/reset-password"

    assert parse_qs(parsed_url.query)["token"] == ["raw+/=reset-token"]


# TEST 7: Email is sent after transaction closes
def test_forgot_password_sends_email_after_commit():

    (
        use_case,
        _,
        uow,
        _,
        email_sender,
    ) = create_test_setup()

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    assert uow.committed is True

    assert uow.exited is True

    assert email_sender.transaction_was_closed is True

    assert uow.events.index("commit") < (uow.events.index("exit"))

    assert uow.events.index("exit") < (uow.events.index("email"))


# TEST 8: Email delivery failure does not expose failure
def test_forgot_password_email_delivery_failure():

    (
        use_case,
        _,
        uow,
        _,
        email_sender,
    ) = create_test_setup(
        email_should_fail=True,
    )

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert uow.committed is True

    assert len(uow.password_reset_tokens.saved_tokens) == 1

    assert len(email_sender.sent_emails) == 1


# TEST 9: Token generation failure rolls back
def test_forgot_password_token_generation_failure():

    (
        use_case,
        _,
        uow,
        _,
        email_sender,
    ) = create_test_setup(
        generate_error=RuntimeError("Token generation failed."),
    )

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False
    assert uow.rolled_back is True

    assert email_sender.sent_emails == []


# TEST 10: Token hashing failure rolls back
def test_forgot_password_token_hashing_failure():

    (
        use_case,
        _,
        uow,
        _,
        email_sender,
    ) = create_test_setup(
        hash_error=RuntimeError("Token hashing failed."),
    )

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False
    assert uow.rolled_back is True

    assert email_sender.sent_emails == []


# TEST 11: Database save failure rolls back
def test_forgot_password_database_save_failure():

    (
        use_case,
        _,
        uow,
        _,
        email_sender,
    ) = create_test_setup(
        database_should_fail=True,
    )

    data = ForgotPasswordInput(
        email="sarah@example.com",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False
    assert uow.rolled_back is True

    assert email_sender.sent_emails == []
