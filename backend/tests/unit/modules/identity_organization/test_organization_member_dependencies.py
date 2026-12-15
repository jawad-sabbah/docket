from app.modules.identity_organization.application.use_cases.get_organization_member import (
    GetOrganizationMember,
)
from app.modules.identity_organization.application.use_cases.list_organization_members import (
    ListOrganizationMembers,
)
from app.modules.identity_organization.application.use_cases.list_pending_invitations import (
    ListPendingInvitations,
)
from app.modules.identity_organization.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SQLAlchemyUnitOfWork,
)
from app.modules.identity_organization.presentation.api import (
    dependencies,
)

# ============================================================
# TEST 1: PROVIDE LIST ORGANIZATION MEMBERS
# ============================================================


def test_get_list_organization_members():

    use_case = dependencies.get_list_organization_members()

    assert isinstance(use_case, ListOrganizationMembers)


# ============================================================
# TEST 2: CORRECT UNIT OF WORK FOR MEMBER LISTING
# ============================================================


def test_list_organization_members_unit_of_work():

    use_case = dependencies.get_list_organization_members()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# ============================================================
# TEST 3: PROVIDE GET ORGANIZATION MEMBER
# ============================================================


def test_get_organization_member():

    use_case = dependencies.get_organization_member()

    assert isinstance(use_case, GetOrganizationMember)


# ============================================================
# TEST 4: CORRECT UNIT OF WORK FOR MEMBER DETAILS
# ============================================================


def test_get_organization_member_unit_of_work():

    use_case = dependencies.get_organization_member()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork


# ============================================================
# TEST 5: PROVIDE LIST PENDING INVITATIONS
# ============================================================


def test_get_list_pending_invitations():

    use_case = dependencies.get_list_pending_invitations()

    assert isinstance(use_case, ListPendingInvitations)


# ============================================================
# TEST 6: CORRECT UNIT OF WORK FOR PENDING INVITATIONS
# ============================================================


def test_list_pending_invitations_unit_of_work():

    use_case = dependencies.get_list_pending_invitations()

    assert use_case._unit_of_work_factory is SQLAlchemyUnitOfWork
