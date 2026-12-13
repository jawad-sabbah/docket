from datetime import timedelta

import pytest

from app.modules.identity_organization.application.use_cases.create_invitation import (
    CreateInvitation,
)
from app.modules.identity_organization.application.use_cases.resend_invitation import (
    ResendInvitation,
)
from app.modules.identity_organization.application.use_cases.revoke_invitation import (
    RevokeInvitation,
)
from app.modules.identity_organization.presentation.api import (
    dependencies,
)


def configure_settings(monkeypatch, expiration_days="7"):

    monkeypatch.setitem(
        dependencies.settings,
        "INVITATION_ACCEPTANCE_URL",
        "https://docket.example.com/accept-invitation",
    )

    monkeypatch.setitem(
        dependencies.settings,
        "INVITATION_EXPIRES_IN_DAYS",
        expiration_days,
    )

    monkeypatch.setattr(
        dependencies,
        "get_email_sender",
        lambda: object(),
    )


# ============================================================
# TEST 1: PROVIDE CREATE INVITATION USE CASE
# ============================================================


def test_get_create_invitation(monkeypatch):

    configure_settings(monkeypatch)

    use_case = dependencies.get_create_invitation()

    assert isinstance(use_case, CreateInvitation)

    assert use_case._invitation_lifetime == timedelta(days=7)


# ============================================================
# TEST 2: ACCEPTANCE URL IS REQUIRED
# ============================================================


def test_get_create_invitation_requires_acceptance_url(
    monkeypatch,
):

    monkeypatch.setitem(
        dependencies.settings,
        "INVITATION_ACCEPTANCE_URL",
        None,
    )

    with pytest.raises(
        RuntimeError,
        match="INVITATION_ACCEPTANCE_URL is not configured.",
    ):
        dependencies.get_create_invitation()


# ============================================================
# TEST 3: INVALID EXPIRATION CONFIGURATION
# ============================================================


@pytest.mark.parametrize(
    "expiration_days",
    [
        "invalid",
        "0",
        "-1",
    ],
)
def test_get_create_invitation_rejects_invalid_expiration(
    monkeypatch,
    expiration_days,
):

    configure_settings(
        monkeypatch,
        expiration_days=expiration_days,
    )

    with pytest.raises(RuntimeError):
        dependencies.get_create_invitation()


# ============================================================
# TEST 4: PROVIDE RESEND INVITATION USE CASE
# ============================================================


def test_get_resend_invitation(monkeypatch):

    configure_settings(monkeypatch)

    use_case = dependencies.get_resend_invitation()

    assert isinstance(use_case, ResendInvitation)

    assert use_case._invitation_lifetime == timedelta(days=7)


# ============================================================
# TEST 5: RESEND REQUIRES ACCEPTANCE URL
# ============================================================


def test_get_resend_invitation_requires_acceptance_url(
    monkeypatch,
):

    monkeypatch.setitem(
        dependencies.settings,
        "INVITATION_ACCEPTANCE_URL",
        None,
    )

    with pytest.raises(
        RuntimeError,
        match="INVITATION_ACCEPTANCE_URL is not configured.",
    ):
        dependencies.get_resend_invitation()


# ============================================================
# TEST 6: RESEND REJECTS INVALID EXPIRATION
# ============================================================


@pytest.mark.parametrize(
    "expiration_days",
    [
        "invalid",
        "0",
        "-1",
    ],
)
def test_get_resend_invitation_rejects_invalid_expiration(
    monkeypatch,
    expiration_days,
):

    configure_settings(
        monkeypatch,
        expiration_days=expiration_days,
    )

    with pytest.raises(RuntimeError):
        dependencies.get_resend_invitation()


# ============================================================
# TEST 7: PROVIDE REVOKE INVITATION USE CASE
# ============================================================


def test_get_revoke_invitation():

    use_case = dependencies.get_revoke_invitation()

    assert isinstance(use_case, RevokeInvitation)
