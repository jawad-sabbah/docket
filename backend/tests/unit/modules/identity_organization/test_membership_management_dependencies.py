from app.modules.identity_organization.application.use_cases.check_permission import (
    CheckPermission,
)
from app.modules.identity_organization.application.use_cases.remove_organization_member import (
    RemoveOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.update_member_role import (
    UpdateMemberRole,
)
from app.modules.identity_organization.domain.services.authorization_service import (
    AuthorizationService,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api import (
    dependencies,
)

# ============================================================
# TEST 1: PROVIDE UPDATE MEMBER ROLE
# ============================================================


def test_get_update_member_role():

    use_case = dependencies.get_update_member_role()

    assert isinstance(use_case, UpdateMemberRole)


# ============================================================
# TEST 2: CORRECT UNIT OF WORK FOR ROLE UPDATE
# ============================================================


def test_update_member_role_unit_of_work():

    use_case = dependencies.get_update_member_role()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# ============================================================
# TEST 3: CENTRALIZED AUTHORIZATION FOR ROLE UPDATE
# ============================================================


def test_update_member_role_permission_checker():

    use_case = dependencies.get_update_member_role()

    assert isinstance(
        use_case._permission_checker,
        CheckPermission,
    )

    assert isinstance(
        use_case._permission_checker._authorization_service,
        AuthorizationService,
    )


# ============================================================
# TEST 4: PROVIDE REMOVE ORGANIZATION MEMBER
# ============================================================


def test_get_remove_organization_member():

    use_case = dependencies.get_remove_organization_member()

    assert isinstance(use_case, RemoveOrganizationMember)


# ============================================================
# TEST 5: CORRECT UNIT OF WORK FOR MEMBER REMOVAL
# ============================================================


def test_remove_organization_member_unit_of_work():

    use_case = dependencies.get_remove_organization_member()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# ============================================================
# TEST 6: CENTRALIZED AUTHORIZATION FOR MEMBER REMOVAL
# ============================================================


def test_remove_organization_member_permission_checker():

    use_case = dependencies.get_remove_organization_member()

    assert isinstance(
        use_case._permission_checker,
        CheckPermission,
    )

    assert isinstance(
        use_case._permission_checker._authorization_service,
        AuthorizationService,
    )
