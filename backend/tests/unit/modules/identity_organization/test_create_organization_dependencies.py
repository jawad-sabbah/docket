from app.modules.identity_organization.application.use_cases.create_organization import (
    CreateOrganization,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api import dependencies


# TEST 1: Successful dependency creation
def test_get_create_organization():

    use_case = dependencies.get_create_organization()

    assert isinstance(use_case, CreateOrganization)


# TEST 2: Correct Unit of Work injected
def test_create_organization_unit_of_work():

    use_case = dependencies.get_create_organization()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork
