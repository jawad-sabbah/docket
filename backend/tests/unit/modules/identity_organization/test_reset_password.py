from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.dto.auth_dto import (
    ResetPasswordInput,
)
from app.modules.identity_organization.application.exceptions import (
    InvalidPasswordResetTokenError,
)
from app.modules.identity_organization.application.use_cases.reset_password import (
    ResetPassword,
)
from app.modules.identity_organization.domain.entities.password_reset_token import (
    PasswordResetToken,
)
from app.modules.identity_organization.domain.entities.user import (
    User,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)

SUCCESS_MESSAGE = "Your password has been reset successfully. You can now sign in."


# Fake User Repository
class FakeUserRepository:
    def __init__(self, user=None, should_fail=False, events=None):

        self.user = user
        self.should_fail = should_fail
        self.events = events if events is not None else []

        self.looked_up_ids = []
        self.updated_users = []

    def get_by_id(self, user_id):

        self.looked_up_ids.append(user_id)

        if self.user is None:
            return None

        if self.user.id == user_id:
            return self.user

        return None

    def update(self, user):

        self.events.append("user_update")

        if self.should_fail:
            raise RuntimeError("User update failed.")

        self.user = user
        self.updated_users.append(user)


# Fake Password Reset Token Repository
class FakePasswordResetTokenRepository:
    def __init__(
        self,
        token=None,
        update_should_fail=False,
        events=None,
    ):

        self.token = token
        self.update_should_fail = update_should_fail

        self.events = events if events is not None else []

        self.lookup_hashes = []
        self.updated_tokens = []
        self.revoked_users = []

    def get_by_token_hash_for_update(self, token_hash):

        self.lookup_hashes.append(token_hash)

        if self.token is None:
            return None

        if self.token.token_hash == token_hash:
            return self.token

        return None

    def update(self, token):

        self.events.append("token_update")

        if self.update_should_fail:
            raise RuntimeError("Token update failed.")

        self.token = token
        self.updated_tokens.append(token)

    def revoke_unused_for_user(
        self,
        user_id,
        revoked_at,
    ):

        self.events.append("revoke_reset_tokens")

        self.revoked_users.append(
            {
                "user_id": user_id,
                "revoked_at": revoked_at,
            }
        )


# Fake Authentication Session Repository
class FakeAuthSessionRepository:
    def __init__(self, should_fail=False, events=None):

        self.should_fail = should_fail
        self.events = events if events is not None else []

        self.revoked_users = []

    def revoke_all_for_user(
        self,
        user_id,
        revoked_at,
    ):

        self.events.append("revoke_sessions")

        if self.should_fail:
            raise RuntimeError("Session revocation failed.")

        self.revoked_users.append(
            {
                "user_id": user_id,
                "revoked_at": revoked_at,
            }
        )


# Fake Unit of Work
class FakeUnitOfWork:
    def __init__(
        self,
        user=None,
        token=None,
        user_update_should_fail=False,
        token_update_should_fail=False,
        session_revoke_should_fail=False,
    ):

        self.events = []

        self.users = FakeUserRepository(
            user=user,
            should_fail=user_update_should_fail,
            events=self.events,
        )

        self.password_reset_tokens = FakePasswordResetTokenRepository(
            token=token,
            update_should_fail=token_update_should_fail,
            events=self.events,
        )

        self.auth_session = FakeAuthSessionRepository(
            should_fail=session_revoke_should_fail,
            events=self.events,
        )

        self.committed = False
        self.rolled_back = False

    def __enter__(self):

        self.events.append("enter")

        return self

    def __exit__(self, exc_type, exc_value, traceback):

        self.events.append("exit")

        if exc_type is not None and not self.committed:
            self.rollback()

        return False

    def commit(self):

        self.events.append("commit")
        self.committed = True

    def rollback(self):

        self.events.append("rollback")
        self.rolled_back = True


# Fake Token Service
class FakeTokenService:
    def __init__(self):

        self.hashed_tokens = []

    def hash_token(self, token):

        self.hashed_tokens.append(token)

        return f"hashed::{token}"


# Fake Password Hasher
class FakePasswordHasher:
    def __init__(self, should_fail=False):

        self.should_fail = should_fail
        self.received_passwords = []
        self.hashed_passwords = []

    def hash_password(self, password):

        self.received_passwords.append(password)

        if self.should_fail:
            raise RuntimeError("Password hashing failed.")

        hashed_password = f"argon2::{password}"

        self.hashed_passwords.append(hashed_password)

        return hashed_password


# Helper: Create User
def create_user():

    now = datetime.now(timezone.utc)

    return User(
        id=uuid4(),
        full_name="Sarah Haddad",
        email=EmailAddress("sarah@example.com"),
        password_hash="old-argon2-hash",
        is_active=True,
        created_at=now,
        updated_at=now,
        email_verified_at=now,
    )


# Helper: Create Password Reset Token
def create_reset_token(
    user_id,
    expires_at=None,
    used_at=None,
    revoked_at=None,
):

    now = datetime.now(timezone.utc)

    return PasswordResetToken(
        id=uuid4(),
        user_id=user_id,
        token_hash="hashed::raw-reset-token",
        expires_at=(expires_at if expires_at is not None else now + timedelta(hours=1)),
        created_at=now,
        used_at=used_at,
        revoked_at=revoked_at,
    )


# Test Setup
def create_test_setup(
    user=None,
    token=None,
    user_exists=True,
    password_hash_should_fail=False,
    user_update_should_fail=False,
    token_update_should_fail=False,
    session_revoke_should_fail=False,
):

    if user is None and user_exists:
        user = create_user()

    if token is None and user is not None:
        token = create_reset_token(user.id)

    elif token is None and not user_exists:
        token = create_reset_token(uuid4())

    uow = FakeUnitOfWork(
        user=user,
        token=token,
        user_update_should_fail=user_update_should_fail,
        token_update_should_fail=token_update_should_fail,
        session_revoke_should_fail=session_revoke_should_fail,
    )

    token_service = FakeTokenService()

    password_hasher = FakePasswordHasher(
        should_fail=password_hash_should_fail,
    )

    def unit_of_work_factory():
        return uow

    use_case = ResetPassword(
        unit_of_work_factory=unit_of_work_factory,
        token_service=token_service,
        password_hasher=password_hasher,
    )

    return (
        use_case,
        user,
        token,
        uow,
        token_service,
        password_hasher,
    )


# TEST 1: Successful password reset
def test_reset_password_success():

    (
        use_case,
        user,
        token,
        uow,
        token_service,
        password_hasher,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    result = use_case.execute(data)

    assert result.message == SUCCESS_MESSAGE

    assert user.password_hash == ("argon2::MyNewStrongPassword123!")

    assert user.password_hash != ("MyNewStrongPassword123!")

    assert token.used_at is not None

    assert token.revoked_at is None

    assert uow.committed is True

    assert uow.rolled_back is False

    assert len(uow.users.updated_users) == 1

    assert len(uow.password_reset_tokens.updated_tokens) == 1

    assert len(uow.password_reset_tokens.revoked_users) == 1

    assert len(uow.auth_session.revoked_users) == 1


# TEST 2: Invalid reset token
def test_reset_password_invalid_token():

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        password_hasher,
    ) = create_test_setup(
        token=None,
    )

    # Force repository to return no token
    uow.password_reset_tokens.token = None

    data = ResetPasswordInput(
        token="unknown-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(InvalidPasswordResetTokenError):
        use_case.execute(data)

    assert token_service.hashed_tokens == ["unknown-token"]

    assert password_hasher.received_passwords == []

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 3: Expired reset token
def test_reset_password_expired_token():

    user = create_user()

    token = create_reset_token(
        user.id,
        expires_at=(datetime.now(timezone.utc) - timedelta(seconds=10)),
    )

    (
        use_case,
        _,
        _,
        uow,
        _,
        password_hasher,
    ) = create_test_setup(
        user=user,
        token=token,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(InvalidPasswordResetTokenError):
        use_case.execute(data)

    assert password_hasher.received_passwords == []

    assert uow.users.updated_users == []

    assert uow.committed is False


# TEST 4: Already used reset token
def test_reset_password_already_used_token():

    user = create_user()

    token = create_reset_token(
        user.id,
        used_at=datetime.now(timezone.utc),
    )

    (
        use_case,
        _,
        _,
        uow,
        _,
        password_hasher,
    ) = create_test_setup(
        user=user,
        token=token,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(InvalidPasswordResetTokenError):
        use_case.execute(data)

    assert password_hasher.received_passwords == []

    assert uow.committed is False


# TEST 5: Revoked reset token
def test_reset_password_revoked_token():

    user = create_user()

    token = create_reset_token(
        user.id,
        revoked_at=datetime.now(timezone.utc),
    )

    (
        use_case,
        _,
        _,
        uow,
        _,
        password_hasher,
    ) = create_test_setup(
        user=user,
        token=token,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(InvalidPasswordResetTokenError):
        use_case.execute(data)

    assert password_hasher.received_passwords == []

    assert uow.committed is False


# TEST 6: User does not exist
def test_reset_password_user_not_found():

    token = create_reset_token(uuid4())

    (
        use_case,
        _,
        _,
        uow,
        _,
        password_hasher,
    ) = create_test_setup(
        user_exists=False,
        token=token,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(InvalidPasswordResetTokenError):
        use_case.execute(data)

    assert password_hasher.received_passwords == []

    assert uow.committed is False


# TEST 7: Incoming reset token is hashed
def test_reset_password_hashes_incoming_token():

    (
        use_case,
        _,
        _,
        uow,
        token_service,
        _,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    use_case.execute(data)

    assert token_service.hashed_tokens == ["raw-reset-token"]

    assert uow.password_reset_tokens.lookup_hashes == ["hashed::raw-reset-token"]


# TEST 8: Password is hashed before persistence
def test_reset_password_hashes_new_password():

    (
        use_case,
        user,
        _,
        _,
        _,
        password_hasher,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    use_case.execute(data)

    assert password_hasher.received_passwords == ["MyNewStrongPassword123!"]

    assert user.password_hash != ("MyNewStrongPassword123!")


# TEST 9: All existing sessions are revoked
def test_reset_password_revokes_all_user_sessions():

    (
        use_case,
        user,
        _,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    use_case.execute(data)

    assert len(uow.auth_session.revoked_users) == 1

    revocation = uow.auth_session.revoked_users[0]

    assert revocation["user_id"] == user.id

    assert revocation["revoked_at"] is not None


# TEST 10: Other unused reset tokens are revoked
def test_reset_password_revokes_other_reset_tokens():

    (
        use_case,
        user,
        token,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    use_case.execute(data)

    assert len(uow.password_reset_tokens.revoked_users) == 1

    revocation = uow.password_reset_tokens.revoked_users[0]

    assert revocation["user_id"] == user.id

    assert revocation["revoked_at"] == token.used_at


# TEST 11: Password hashing failure rolls back
def test_reset_password_hashing_failure():

    (
        use_case,
        _,
        token,
        uow,
        _,
        _,
    ) = create_test_setup(
        password_hash_should_fail=True,
    )

    original_password_hash = uow.users.user.password_hash

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.users.user.password_hash == original_password_hash

    assert token.used_at is None

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 12: User update failure rolls back
def test_reset_password_user_update_failure():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        user_update_should_fail=True,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True

    assert uow.password_reset_tokens.updated_tokens == []


# TEST 13: Reset token update failure rolls back
def test_reset_password_token_update_failure():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        token_update_should_fail=True,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True

    assert uow.auth_session.revoked_users == []


# TEST 14: Session revocation failure rolls back
def test_reset_password_session_revocation_failure():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup(
        session_revoke_should_fail=True,
    )

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    with pytest.raises(RuntimeError):
        use_case.execute(data)

    assert uow.committed is False

    assert uow.rolled_back is True


# TEST 15: All operations happen before commit
def test_reset_password_transaction_order():

    (
        use_case,
        _,
        _,
        uow,
        _,
        _,
    ) = create_test_setup()

    data = ResetPasswordInput(
        token="raw-reset-token",
        new_password="MyNewStrongPassword123!",
    )

    use_case.execute(data)

    events = uow.events

    assert events.index("user_update") < (events.index("token_update"))

    assert events.index("token_update") < (events.index("revoke_reset_tokens"))

    assert events.index("revoke_reset_tokens") < (events.index("revoke_sessions"))

    assert events.index("revoke_sessions") < (events.index("commit"))
