from collections.abc import AsyncIterable, AsyncIterator
from typing import Protocol, runtime_checkable
from uuid import UUID


@runtime_checkable
class DocumentStorage(Protocol):
    async def store(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
        content: AsyncIterable[bytes],
        content_type: str | None = None,
    ) -> None:
        """
        Store document binary content using an organization-scoped key.
        """

    def retrieve(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> AsyncIterator[bytes]:
        """
        Retrieve document content as an asynchronous binary stream.
        """

    async def exists(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> bool:
        """
        Check whether a document exists in the specified organization.
        """

    async def delete(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> None:
        """
        Delete a document object from storage.
        """
