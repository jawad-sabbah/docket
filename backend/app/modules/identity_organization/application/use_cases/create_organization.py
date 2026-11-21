from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.modules.identity_organization.application.dto.organization_dto import (
    CreateOrganizationInput,
    CreateOrganizationOutput,
)
from app.modules.identity_organization.application.exceptions import (
    OrganizationSlugUnavailableError,
)
from app.modules.identity_organization.application.interfaces.unit_of_work import (
    UnitOfWork,
)
from app.modules.identity_organization.domain.entities.membership import (
    Membership,
)
from app.modules.identity_organization.domain.entities.organization import Organization
from app.modules.identity_organization.domain.services.organization_naming import (
    build_organization_slug_candidate,
    generate_organization_slug,
    normalize_organization_name,
)
from app.modules.identity_organization.domain.value_objects.membership_role import (
    MembershipRole,
)


class CreateOrganization:
    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
    ):
        self._unit_of_work_factory = unit_of_work_factory

    def execute(
        self,
        data: CreateOrganizationInput,
        *,
        owner_user_id: UUID,
    ) -> CreateOrganizationOutput:

        # 1. normalize the organization name that we get it from CreateOrganizationInput through fun
        organization_name = normalize_organization_name(data.name)

        # 2.generate the slug from the org name
        slug = generate_organization_slug(organization_name)

        # 3. Start database transaction
        with self._unit_of_work_factory() as uow:
            # 4. Find available slug
            available_slug = None

            for attempt in range(1, 1001):
                candidate = build_organization_slug_candidate(
                    slug,
                    attempt,
                )

                existing_organization = uow.organizations.get_by_slug(candidate)

                if existing_organization is None:
                    available_slug = candidate
                    break

            if available_slug is None:
                raise OrganizationSlugUnavailableError(
                    "Unable to generate a unique organization slug."
                )

            organization_id = uuid4()
            now = datetime.now(timezone.utc)
            # 5. Create Organization entity
            organization = Organization(
                id=organization_id,
                name=organization_name,
                slug=available_slug,
                status="active",
                created_at=now,
                updated_at=now,
            )

            # 6. save the record
            uow.organizations.save(organization)

            # 7. Create Membership entity
            membership = Membership(
                id=uuid4(),
                user_id=owner_user_id,
                organization_id=organization.id,
                role=MembershipRole.OWNER,
                status="active",
                created_at=now,
                updated_at=now,
            )

            # 8. save the record
            uow.memberships.save(membership)

            # 9. commit the transaction
            uow.commit()

        return CreateOrganizationOutput(
            id=organization.id,
            name=organization.name,
            slug=organization.slug,
            status=organization.status,
            role=MembershipRole.OWNER,
        )
