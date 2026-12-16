from app.modules.identity_organization.domain.exceptions import (
    LastActiveOrganizationOwnerError,
    OrganizationOwnerModificationNotAllowedError,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class MembershipManagementPolicy:
    """
    Contains membership modification safeguards.

    General permissions are handled by DOC-23.

    This policy handles additional protections for
    organization Owner memberships.
    """

    @staticmethod
    def ensure_owner_membership_can_be_modified(
        *,
        actor_role: MembershipRole,
        target_role: MembershipRole,
        active_owner_count: int,
    ) -> None:
        """
        Validates whether an Owner membership can be modified.

        Rules:
            - Only an Owner can modify another Owner membership.
            - At least one other active Owner must remain.
        """

        if target_role != MembershipRole.OWNER:
            return

        if actor_role != MembershipRole.OWNER:
            raise OrganizationOwnerModificationNotAllowedError(
                "Only an organization Owner can modify another Owner membership."
            )

        if active_owner_count <= 1:
            raise LastActiveOrganizationOwnerError(
                "The last active organization Owner cannot be demoted or removed."
            )
