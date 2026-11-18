
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    VerifyEmailInput,
)

from app.modules.identity_organization.application.use_cases.verify_email import (
    VerifyEmail,
)

from app.modules.identity_organization.domain.entities.user import User

from app.modules.identity_organization.domain.entities.email_verification_token import (
    EmailVerificationToken,
)

from app.modules.identity_organization.domain.exceptions import (
    InvalidVerificationTokenError,
)

from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)


RAW_TOKEN = "raw-verification-token"


# Fake Token Service
class FakeTokenService:

    def hash_token(self, token):
        return f"hashed::{token}"


# Fake User Repository
class FakeUserRepository:

    def __init__(self, users=None, fail_on_update=False):
        self.users = users or {}
        self.updated_users = []
        self.fail_on_update = fail_on_update

    def get_by_id(self, user_id):
        return self.users.get(user_id)

    def update(self, user):

        if self.fail_on_update:
            raise RuntimeError("Database update failed.")

        self.updated_users.append(user)


# Fake Email Verification Token Repository
class FakeEmailVerificationTokenRepository:

    def __init__(self, tokens=None):
        self.tokens = tokens or {}
        self.updated_tokens = []
        self.lock_lookup_calls = 0

    def get_by_hash_for_update(self, token_hash):

        self.lock_lookup_calls += 1

        return self.tokens.get(token_hash)

    def update(self, token):
        self.updated_tokens.append(token)


# Fake Unit of Work
class FakeUnitOfWork:

    def __init__(self, users, tokens):

        self.users = users

        self.email_verification_tokens = tokens

        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if exc_type is not None and not self.committed:
            self.rollback()

        return False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


# Helper: create User
def create_user(
    email="sarah@example.com",
    email_verified_at=None,
):

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress(email),
        password_hash="argon2-hashed-password",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=email_verified_at,
    )


# Helper: create verification token
def create_verification_token(
    user_id,
    email="sarah@example.com",
    expires_at=None,
    used_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return EmailVerificationToken(
        id=uuid4(),
        user_id=user_id,
        email=EmailAddress(email),
        token_hash=f"hashed::{RAW_TOKEN}",
        expires_at=expires_at or now + timedelta(hours=24),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# Test setup
def create_test_setup(
    token_exists=True,
    user_exists=True,
    user_email="sarah@example.com",
    token_email="sarah@example.com",
    expires_at=None,
    used_at=None,
    revoked_at=None,
    email_verified_at=None,
    fail_on_user_update=False,
):

    user = create_user(
        email=user_email,
        email_verified_at=email_verified_at,
    )

    token = create_verification_token(
        user_id=user.id,
        email=token_email,
        expires_at=expires_at,
        used_at=used_at,
        revoked_at=revoked_at,
    )

    user_repository = FakeUserRepository(
        users={user.id: user} if user_exists else {},
        fail_on_update=fail_on_user_update,
    )

    token_hash = f"hashed::{RAW_TOKEN}"

    token_repository = FakeEmailVerificationTokenRepository(
        tokens={token_hash: token} if token_exists else {}
    )

    uow = FakeUnitOfWork(
        user_repository,
        token_repository,
    )

    factory_calls = []

    def unit_of_work_factory():

        factory_calls.append(True)

        return uow

    use_case = VerifyEmail(
        unit_of_work_factory=unit_of_work_factory,
        token_service=FakeTokenService(),
    )

    return (
        use_case,
        user,
        token,
        uow,
        user_repository,
        token_repository,
        factory_calls,
    )


# TEST 1: Successful email verification
def test_verify_email_success():

    (
        use_case,
        user,
        token,
        uow,
        user_repository,
        token_repository,
        _,
    ) = create_test_setup()

    data = VerifyEmailInput(token=RAW_TOKEN)

    result = use_case.execute(data)

    assert result.user_id == user.id

    assert result.email == "sarah@example.com"

    assert result.email_verified_at is not None

    assert user.email_verified_at is not None

    assert user.updated_at == user.email_verified_at

    assert token.used_at == user.email_verified_at

    assert token.revoked_at is None

    assert len(user_repository.updated_users) == 1

    assert len(token_repository.updated_tokens) == 1

    assert token_repository.lock_lookup_calls == 1

    assert uow.committed is True

    assert uow.rolled_back is False


# TEST 2: Unknown token
def test_verify_email_unknown_token():

    (
        use_case,
        _,
        _,
        uow,
        _,
        token_repository,
        _,
    ) = create_test_setup(token_exists=False)

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True

    assert len(token_repository.updated_tokens) == 0


# TEST 3: Expired token
def test_verify_email_expired_token():

    expired_time = datetime.now(timezone.utc) - timedelta(hours=1)

    (
        use_case,
        user,
        token,
        uow,
        user_repository,
        token_repository,
        _,
    ) = create_test_setup(
        expires_at=expired_time
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert user.email_verified_at is None

    assert token.used_at is None

    assert uow.committed is False

    assert uow.rolled_back is True

    assert len(user_repository.updated_users) == 0

    assert len(token_repository.updated_tokens) == 0


# TEST 4: Already-used token
def test_verify_email_already_used_token():

    used_time = datetime.now(timezone.utc)

    (
        use_case,
        user,
        token,
        uow,
        _,
        _,
        _,
    ) = create_test_setup(
        used_at=used_time
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert user.email_verified_at is None

    assert token.used_at == used_time

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 5: Revoked token
def test_verify_email_revoked_token():

    revoked_time = datetime.now(timezone.utc)

    (
        use_case,
        user,
        token,
        uow,
        _,
        _,
        _,
    ) = create_test_setup(
        revoked_at=revoked_time
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert user.email_verified_at is None

    assert token.revoked_at == revoked_time

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 6: User does not exist
def test_verify_email_user_not_found():

    (
        use_case,
        _,
        token,
        uow,
        user_repository,
        token_repository,
        _,
    ) = create_test_setup(
        user_exists=False
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True

    assert len(user_repository.updated_users) == 0

    assert len(token_repository.updated_tokens) == 0


# TEST 7: Token email does not match current user email
def test_verify_email_address_mismatch():

    (
        use_case,
        user,
        token,
        uow,
        user_repository,
        token_repository,
        _,
    ) = create_test_setup(
        user_email="new@example.com",
        token_email="old@example.com",
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert user.email_verified_at is None

    assert token.used_at is None

    assert uow.committed is False

    assert uow.rolled_back is True

    assert len(user_repository.updated_users) == 0

    assert len(token_repository.updated_tokens) == 0


# TEST 8: User is already verified
def test_verify_email_user_already_verified():

    verified_time = datetime.now(timezone.utc)

    (
        use_case,
        user,
        token,
        uow,
        _,
        _,
        _,
    ) = create_test_setup(
        email_verified_at=verified_time
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert user.email_verified_at == verified_time

    assert token.used_at is None

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 9: Empty token
def test_verify_email_empty_token():

    (
        use_case,
        _,
        _,
        _,
        _,
        _,
        factory_calls,
    ) = create_test_setup()

    data = VerifyEmailInput(token="")

    with pytest.raises(InvalidVerificationTokenError):
        use_case.execute(data)

    assert len(factory_calls) == 0


# TEST 10: Transaction rollback on repository failure
def test_verify_email_rolls_back_on_database_failure():

    (
        use_case,
        _,
        token,
        uow,
        _,
        token_repository,
        _,
    ) = create_test_setup(
        fail_on_user_update=True
    )

    data = VerifyEmailInput(token=RAW_TOKEN)

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True

    assert len(token_repository.updated_tokens) == 0
