from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.identity_organization.domain.exceptions import (
    MembershipAlreadyInactiveError,
    MembershipNotActiveError,
    MembershipNotInactiveError,
    OwnerRoleAssignmentNotAllowedError,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


@dataclass
class Membership:
    id: UUID
    user_id: UUID
    organization_id: UUID
    role: MembershipRole
    status: str
    created_at: datetime
    updated_at: datetime

    def __post_init__(self):

        self.role = self._normalize_role(self.role)

    @staticmethod
    def _normalize_role(
        role: MembershipRole | str,
    ) -> MembershipRole:

        if isinstance(role, MembershipRole):
            return role

        try:
            return MembershipRole(role)

        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid membership role.") from exc

    @staticmethod
    def _validate_modification_timestamp(
        now: datetime,
    ) -> None:

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError(
                "Membership modification timestamp must be timezone-aware."
            )

    def reactivate(
        self,
        role: MembershipRole,
        now: datetime,
    ) -> None:
        """
        Reactivates an inactive organization membership.

        The role is updated using the role assigned
        in the accepted invitation.

        """

        if self.status != "inactive":
            raise MembershipNotInactiveError(
                "Only inactive memberships can be reactivated."
            )

        if not isinstance(role, MembershipRole):
            try:
                role = MembershipRole(role)

            except (ValueError, TypeError) as exc:
                raise ValueError("Invalid membership role.") from exc

        self.role = role
        self.status = "active"
        self.updated_at = now

    def change_role(
        self,
        new_role: MembershipRole,
        now: datetime,
    ) -> None:
        """
        Changes the role of an active organization membership.

        OWNER cannot be assigned through this generic operation.
        Ownership changes must follow the approved ownership workflow.
        """

        if self.status != "active":
            raise MembershipNotActiveError(
                "Only active memberships can have their roles changed."
            )

        new_role = self._normalize_role(new_role)

        if new_role == MembershipRole.OWNER:
            raise OwnerRoleAssignmentNotAllowedError(
                "The OWNER role cannot be assigned through "
                "the generic role update operation."
            )

        self._validate_modification_timestamp(now)

        self.role = new_role
        self.updated_at = now

    def deactivate(
        self,
        now: datetime,
    ) -> None:
        """
        Deactivates an active organization membership.

        Preserves the global user account, membership identity,
        organization relationship, original role and creation date.

        Last-owner protection must be checked by the application
        workflow before this method is called.
        """

        if self.status == "inactive":
            raise MembershipAlreadyInactiveError(
                "This organization membership is already inactive."
            )

        if self.status != "active":
            raise MembershipNotActiveError(
                "Only active memberships can be deactivated."
            )

        self._validate_modification_timestamp(now)

        self.status = "inactive"
        self.updated_at = now
