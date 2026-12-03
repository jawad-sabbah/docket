from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest

from app.modules.identity_organization.application.exceptions import (
    EmailDeliveryError,
)
from app.modules.identity_organization.application.services.invitation_token_manager import (
    InvitationTokenManager,
)
from app.modules.identity_organization.application.use_cases.send_invitation_email import (
    SendInvitationEmail,
)
from app.modules.identity_organization.domain.entities.invitation import (
    Invitation,
)
from app.modules.identity_organization.domain.exceptions import (
    InvalidInvitationTokenError,
    InvitationExpiredError,
    InvitationNotPendingError,
)
from app.modules.identity_organization.domain.value_objects.email_address import (
    EmailAddress,
)
from app.modules.identity_organization.domain.value_objects.invitation_status import (
    InvitationStatus,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.infrastructure.security.opaque_token_service import (
    OpaqueTokenService,
)


class FakeEmailSender:
    def __init__(self, error=None):

        self.error = error
        self.calls = []

    def send_invitation_email(self, **kwargs):

        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error


@pytest.fixture
def token_manager():

    return InvitationTokenManager(
        token_service=OpaqueTokenService(),
    )


@pytest.fixture
def generated_token(token_manager):

    return token_manager.generate()


def create_invitation(token_hash, status=InvitationStatus.PENDING):

    now = datetime.now(timezone.utc)

    return Invitation(
        id=uuid4(),
        organization_id=uuid4(),
        invited_email=EmailAddress("sarah@example.com"),
        invited_by_membership_id=uuid4(),
        assigned_role=MembershipRole.EDITOR,
        token_hash=token_hash,
        status=status,
        expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )


def create_use_case(
    email_sender,
    token_manager,
    acceptance_url="https://docket.example.com/accept-invitation",
):

    return SendInvitationEmail(
        email_sender=email_sender,
        token_manager=token_manager,
        invitation_acceptance_url=acceptance_url,
    )


# ============================================================
# TEST 1: SEND INVITATION SUCCESSFULLY
# ============================================================


def test_send_invitation_email_success(
    token_manager,
    generated_token,
):

    invitation = create_invitation(generated_token.token_hash)

    sender = FakeEmailSender()

    use_case = create_use_case(
        sender,
        token_manager,
    )

    now = datetime.now(timezone.utc)

    use_case.execute(
        invitation=invitation,
        raw_token=generated_token.raw_token,
        organization_name="ABC Restaurant",
        now=now,
    )

    assert len(sender.calls) == 1

    call = sender.calls[0]

    assert call["recipient"] == invitation.invited_email

    assert call["organization_name"] == "ABC Restaurant"

    assert call["assigned_role"] == MembershipRole.EDITOR

    assert call["expires_at"] == invitation.expires_at

    parsed_url = urlsplit(call["invitation_url"])

    assert parsed_url.scheme == "https"

    assert parsed_url.netloc == "docket.example.com"

    assert parse_qs(parsed_url.query)["token"] == [generated_token.raw_token]


# ============================================================
# TEST 2: INVALID TOKEN IS REJECTED
# ============================================================


def test_invalid_token_is_rejected(
    token_manager,
    generated_token,
):

    invitation = create_invitation(generated_token.token_hash)

    sender = FakeEmailSender()

    use_case = create_use_case(
        sender,
        token_manager,
    )

    with pytest.raises(InvalidInvitationTokenError):
        use_case.execute(
            invitation=invitation,
            raw_token="wrong-token",
            organization_name="ABC Restaurant",
            now=datetime.now(timezone.utc),
        )

    assert sender.calls == []


# ============================================================
# TEST 3: NON-PENDING INVITATION IS REJECTED
# ============================================================


def test_non_pending_invitation_is_rejected(
    token_manager,
    generated_token,
):

    invitation = create_invitation(
        generated_token.token_hash,
        status=InvitationStatus.REVOKED,
    )

    sender = FakeEmailSender()

    use_case = create_use_case(
        sender,
        token_manager,
    )

    with pytest.raises(InvitationNotPendingError):
        use_case.execute(
            invitation=invitation,
            raw_token=generated_token.raw_token,
            organization_name="ABC Restaurant",
            now=datetime.now(timezone.utc),
        )

    assert sender.calls == []


# ============================================================
# TEST 4: EXPIRED INVITATION IS REJECTED
# ============================================================


def test_expired_invitation_is_rejected(
    token_manager,
    generated_token,
):

    invitation = create_invitation(generated_token.token_hash)

    now = invitation.expires_at

    sender = FakeEmailSender()

    use_case = create_use_case(
        sender,
        token_manager,
    )

    with pytest.raises(InvitationExpiredError):
        use_case.execute(
            invitation=invitation,
            raw_token=generated_token.raw_token,
            organization_name="ABC Restaurant",
            now=now,
        )

    assert sender.calls == []


# ============================================================
# TEST 5: EMAIL DELIVERY FAILURE IS PROPAGATED
# ============================================================


def test_email_delivery_failure_is_propagated(
    token_manager,
    generated_token,
):

    invitation = create_invitation(generated_token.token_hash)

    delivery_error = EmailDeliveryError("Failed to send invitation email.")

    sender = FakeEmailSender(
        error=delivery_error,
    )

    use_case = create_use_case(
        sender,
        token_manager,
    )

    with pytest.raises(EmailDeliveryError) as exc_info:
        use_case.execute(
            invitation=invitation,
            raw_token=generated_token.raw_token,
            organization_name="ABC Restaurant",
            now=datetime.now(timezone.utc),
        )

    assert exc_info.value is delivery_error

    assert len(sender.calls) == 1


# ============================================================
# TEST 6: INVALID ACCEPTANCE URL IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "url",
    [
        "",
        "/accept-invitation",
        "javascript:alert(1)",
        "https://docket.example.com/accept#fragment",
    ],
)
def test_invalid_acceptance_url_is_rejected(
    token_manager,
    url,
):

    with pytest.raises(ValueError):
        create_use_case(
            FakeEmailSender(),
            token_manager,
            acceptance_url=url,
        )


# ============================================================
# TEST 7: PRECONFIGURED QUERY PARAMETERS ARE PRESERVED
# ============================================================


def test_acceptance_url_preserves_existing_query(
    token_manager,
    generated_token,
):

    invitation = create_invitation(generated_token.token_hash)

    sender = FakeEmailSender()

    use_case = create_use_case(
        sender,
        token_manager,
        acceptance_url=("https://docket.example.com/accept?source=email"),
    )

    use_case.execute(
        invitation=invitation,
        raw_token=generated_token.raw_token,
        organization_name="ABC Restaurant",
        now=datetime.now(timezone.utc),
    )

    query = parse_qs(urlsplit(sender.calls[0]["invitation_url"]).query)

    assert query["source"] == ["email"]

    assert query["token"] == [generated_token.raw_token]
