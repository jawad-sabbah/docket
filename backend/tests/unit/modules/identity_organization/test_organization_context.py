from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)
from app.modules.identity_organization.domain.value_objects.organization_context import (
    OrganizationContext,
)


def test_create_organization_context():

    user_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()

    context = OrganizationContext(
        user_id=user_id,
        organization_id=organization_id,
        membership_id=membership_id,
        role=MembershipRole.EDITOR,
    )

    assert context.user_id == user_id
    assert context.organization_id == organization_id
    assert context.membership_id == membership_id
    assert context.role == MembershipRole.EDITOR


def test_organization_context_is_immutable():

    context = OrganizationContext(
        user_id=uuid4(),
        organization_id=uuid4(),
        membership_id=uuid4(),
        role=MembershipRole.EDITOR,
    )

    with pytest.raises(FrozenInstanceError):
        setattr(context, "role", MembershipRole.VIEWER)
