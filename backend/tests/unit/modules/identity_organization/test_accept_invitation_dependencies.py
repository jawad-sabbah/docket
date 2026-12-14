from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.accept_invitation import (
    AcceptInvitation,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)
from app.modules.identity_organization.presentation.api import (
    dependencies,
)

# ============================================================
# TEST 1: PROVIDE ACCEPT INVITATION USE CASE
# ============================================================


def test_get_accept_invitation(monkeypatch):

    def fake_unit_of_work_factory():
        pass

    monkeypatch.setattr(
        dependencies,
        "SQLAlchemyUnitOfWork",
        fake_unit_of_work_factory,
    )

    use_case = dependencies.get_accept_invitation()

    assert isinstance(use_case, AcceptInvitation)

    assert use_case._unit_of_work_factory is (fake_unit_of_work_factory)


# ============================================================
# TEST 2: USE EXISTING INVITATION TOKEN MANAGER
# ============================================================


def test_get_accept_invitation_uses_token_manager():

    use_case = dependencies.get_accept_invitation()

    assert isinstance(
        use_case._token_manager,
        InvitationTokenManager,
    )


# ============================================================
# TEST 3: USE EXISTING OPAQUE TOKEN SERVICE
# ============================================================


def test_get_accept_invitation_uses_opaque_token_service():

    use_case = dependencies.get_accept_invitation()

    assert isinstance(
        use_case._token_manager._token_service,
        OpaqueTokenService,
    )
