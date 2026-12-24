from typing import Protocol, runtime_checkable
from uuid import UUID

from app.modules.document_management.domain.entities.document import (
    Document,
)


@runtime_checkable
class DocumentRepository(Protocol):
    def add(self, document: Document) -> None: ...

    def get_by_id(self, document_id: UUID) -> Document | None:
        """
        Retrieve a document by its unique identifier.
        """

    def get_by_organization(
        self,
        organization_id: UUID,
    ) -> list[Document]:
        """
        Retrieve documents belonging to an organization.
        """

    def update(self, document: Document) -> None: ...
