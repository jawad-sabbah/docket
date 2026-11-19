from app.modules.identity_organization.application.use_cases.logout_user import (
    LogoutUser,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api import dependencies


# TEST 1: Successful dependency creation
def test_get_logout_user():

    use_case = dependencies.get_logout_user()

    assert isinstance(use_case, LogoutUser)


# TEST 2: Correct token service injected
def test_get_logout_user_token_service():

    use_case = dependencies.get_logout_user()

    assert isinstance(
        use_case._token_service,
        OpaqueTokenService,
    )


# TEST 3: Correct Unit of Work injected
def test_get_logout_user_unit_of_work():

    use_case = dependencies.get_logout_user()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork
