from app.modules.identity_organization.application.use_cases.reset_password import (
    ResetPassword,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.argon2_hasher import (
    Argon2PasswordHasher,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api import dependencies


# TEST 1: Successful dependency creation
def test_get_reset_password():

    use_case = dependencies.get_reset_password()

    assert isinstance(use_case, ResetPassword)


# TEST 2: Correct Unit of Work injected
def test_reset_password_unit_of_work():

    use_case = dependencies.get_reset_password()

    assert use_case._unit_of_work_factory is (SQLAlchemyUnitOfWork)


# TEST 3: Correct TokenService injected
def test_reset_password_token_service():

    use_case = dependencies.get_reset_password()

    assert isinstance(
        use_case._token_service,
        OpaqueTokenService,
    )


# TEST 4: Correct PasswordHasher injected
def test_reset_password_password_hasher():

    use_case = dependencies.get_reset_password()

    assert isinstance(
        use_case._password_hasher,
        Argon2PasswordHasher,
    )
