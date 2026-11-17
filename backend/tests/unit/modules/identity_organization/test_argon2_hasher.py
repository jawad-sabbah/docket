from app.modules.identity_organization.infrastructure.security.argon2_hasher import (
    Argon2PasswordHasher,
)


def test_password_hashing():

    hasher = Argon2PasswordHasher()

    password = "MyStrongPassword123!"

    hashed_password = hasher.hash_password(password)

    assert hashed_password != password

    assert hashed_password.startswith("$argon2id$")

    assert hasher.verify_password(
        password,
        hashed_password,
    )

    assert not hasher.verify_password(
        "WrongPassword123!",
        hashed_password,
    )
