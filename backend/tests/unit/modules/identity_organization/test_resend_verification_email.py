
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    ResendVerificationEmailInput,
)
from app.modules.identity_organization.application.use_cases.resend_verification_email import (
    ResendVerificationEmail,
)
from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.domain.entities.user import User
from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)
from app.modules.identity_organization.domain.services.password_policy import (
    PasswordPolicy,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


RAW_TOKEN = "raw-new-verification-token"

GENERIC_MESSAGE = (
    "If an eligible account exists, a verification email will be sent."
)


# Fake User Repository
class FakeUserRepository:

    def __init__(self, user=None):
        self.user = user

    def get_by_email(self, email):

        if self.user is None:
            return None

        if self.user.email.value == email.value:
            return self.user

        return None


# Fake Email Verification Token Repository
class FakeEmailVerificationTokenRepository:

    def __init__(self, tokens=None):
        self.tokens = tokens or []
        self.added_tokens = []
        self.revocation_calls = []

    def add(self, token):
        self.tokens.append(token)
        self.added_tokens.append(token)

    def revoke_unused_for_user(
        self,
        user_id,
        email,
        revoked_at,
    ):

        self.revocation_calls.append({
            "user_id": user_id,
            "email": email.value,
            "revoked_at": revoked_at,
        })

        for token in self.tokens:

            if (
                token.user_id == user_id
                and token.email.value == email.value
                and token.used_at is None
                and token.revoked_at is None
            ):
                token.revoked_at = revoked_at


# Fake Unit of Work
class FakeUnitOfWork:

    def __init__(self, user, tokens):

        self.users = FakeUserRepository(user)

        self.email_verification_tokens = (
            FakeEmailVerificationTokenRepository(tokens)
        )

        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if not self.committed:
            self.rollback()

        return False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


# Fake Token Service
class FakeTokenService:

    def generate_token(self):
        return RAW_TOKEN

    def hash_token(self, token):
        return f"hashed::{token}"


# Fake Email Sender
class FakeEmailSender:

    def __init__(self, should_fail=False):

        self.should_fail = should_fail
        self.calls = []
        self.committed_at_send = None
        self.uow = None

    def send_verification_email(
        self,
        recipient,
        verification_url,
    ):

        self.calls.append({
            "recipient": recipient.value,
            "verification_url": verification_url,
        })

        self.committed_at_send = self.uow.committed

        if self.should_fail:
            raise EmailDeliveryError(
                "Email delivery failed."
            )


# Helper: Create User
def create_user(email_verified_at=None):

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="argon2-hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=email_verified_at,
    )


# Helper: Create Previous Verification Token
def create_previous_token(
    user_id,
    used_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return EmailVerificationToken(
        id=uuid4(),
        user_id=user_id,
        email=EmailAddress("sarah@example.com"),
        token_hash=f"old-hash-{uuid4().hex}",
        expires_at=now + timedelta(hours=24),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# Test Setup
def create_test_setup(
    user=None,
    previous_tokens=None,
    should_fail=False,
):

    if user is None:
        user = create_user()

    uow = FakeUnitOfWork(
        user=user,
        tokens=previous_tokens,
    )

    email_sender = FakeEmailSender(
        should_fail=should_fail,
    )

    email_sender.uow = uow

    token_service = FakeTokenService()

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = ResendVerificationEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        email_sender=email_sender,
        email_verification_url=(
            "http://localhost:3000/verify-email"
        ),
    )

    return (
        use_case,
        user,
        uow,
        email_sender,
        factory_calls,
    )


# TEST 1: Successful resend
def test_resend_verification_email_success():

    (
        use_case,
        user,
        uow,
        email_sender,
        _,
    ) = create_test_setup()

    data = ResendVerificationEmailInput(
        email=" SARAH@Example.com ",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert uow.committed is True
    assert uow.rolled_back is False

    assert len(
        uow.email_verification_tokens.added_tokens
    ) == 1

    saved_token = (
        uow.email_verification_tokens.added_tokens[0]
    )

    assert saved_token.user_id == user.id
    assert saved_token.email.value == "sarah@example.com"

    assert saved_token.token_hash == (
        "hashed::raw-new-verification-token"
    )

    assert saved_token.used_at is None
    assert saved_token.revoked_at is None

    assert len(email_sender.calls) == 1

    assert email_sender.calls[0]["recipient"] == (
        "sarah@example.com"
    )

    assert "token=raw-new-verification-token" in (
        email_sender.calls[0]["verification_url"]
    )


# TEST 2: Unknown email
def test_resend_verification_email_unknown_user():

    (
        use_case,
        _,
        uow,
        email_sender,
        _,
    ) = create_test_setup(user=None)

    data = ResendVerificationEmailInput(
        email="unknown@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert len(
        uow.email_verification_tokens.added_tokens
    ) == 0

    assert len(email_sender.calls) == 0

    assert uow.committed is False


# TEST 3: Already verified user
def test_resend_verification_email_already_verified():

    verified_time = datetime.now(timezone.utc)

    user = create_user(
        email_verified_at=verified_time,
    )

    (
        use_case,
        _,
        uow,
        email_sender,
        _,
    ) = create_test_setup(user=user)

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert len(
        uow.email_verification_tokens.added_tokens
    ) == 0

    assert len(email_sender.calls) == 0

    assert uow.committed is False


# TEST 4: Previous unused tokens are revoked
def test_resend_revokes_previous_unused_tokens():

    user = create_user()

    old_token = create_previous_token(
        user.id,
    )

    (
        use_case,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        previous_tokens=[old_token],
    )

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    assert old_token.revoked_at is not None

    assert old_token.used_at is None

    assert len(
        uow.email_verification_tokens.revocation_calls
    ) == 1

    assert uow.committed is True


# TEST 5: Previously used tokens remain unchanged
def test_resend_does_not_revoke_used_tokens():

    user = create_user()

    used_time = datetime.now(timezone.utc)

    used_token = create_previous_token(
        user.id,
        used_at=used_time,
    )

    (
        use_case,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user=user,
        previous_tokens=[used_token],
    )

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    assert used_token.used_at == used_time

    assert used_token.revoked_at is None

    assert uow.committed is True


# TEST 6: Email delivery failure
def test_resend_succeeds_when_email_delivery_fails():

    (
        use_case,
        user,
        uow,
        email_sender,
        _,
    ) = create_test_setup(
        should_fail=True,
    )

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    result = use_case.execute(data)

    assert result.message == GENERIC_MESSAGE

    assert uow.committed is True
    assert uow.rolled_back is False

    assert len(
        uow.email_verification_tokens.added_tokens
    ) == 1

    assert len(email_sender.calls) == 1

    assert email_sender.committed_at_send is True


# TEST 7: New token expires after 24 hours
def test_resend_token_expires_after_24_hours():

    (
        use_case,
        _,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    saved_token = (
        uow.email_verification_tokens.added_tokens[0]
    )

    assert saved_token.expires_at == (
        saved_token.created_at + timedelta(hours=24)
    )


# TEST 8: Email is sent only after database commit
def test_resend_sends_email_after_commit():

    (
        use_case,
        _,
        uow,
        email_sender,
        _,
    ) = create_test_setup()

    data = ResendVerificationEmailInput(
        email="sarah@example.com",
    )

    use_case.execute(data)

    assert uow.committed is True

    assert email_sender.committed_at_send is True

    assert len(email_sender.calls) == 1
