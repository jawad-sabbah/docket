from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass(frozen=True)
class OrganizationMemberOutput:
    """
    Represents an organization member returned by the application.
    """

    membership_id: UUID
    user_id: UUID
    full_name: str
    email: str
    role: MembershipRole
    status: str
    joined_at: datetime


@dataclass(frozen=True)
class ListOrganizationMembersOutput:
    """
    Represents a paginated list of organization members.
    """

    items: list[OrganizationMemberOutput]

    page: int
    page_size: int

    total_items: int
    total_pages: int

    has_next: bool
    has_previous: bool


@dataclass(frozen=True)
class UpdateMemberRoleOutput:
    """
    Represents a successful organization member role update.

    Contains the information required for future audit integration.
    """

    acting_user_id: UUID
    organization_id: UUID
    membership_id: UUID

    previous_role: MembershipRole
    new_role: MembershipRole

    modified_at: datetime


@dataclass(frozen=True)
class RemoveOrganizationMemberOutput:
    """
    Represents a successful organization membership removal.

    Contains the information required for future audit integration.
    """

    acting_user_id: UUID
    organization_id: UUID
    membership_id: UUID

    previous_role: MembershipRole

    previous_status: str
    new_status: str

    removed_at: datetime
