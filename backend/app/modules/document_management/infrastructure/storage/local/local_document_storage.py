import asyncio
import os
from collections.abc import AsyncIterable, AsyncIterator
from pathlib import Path
from uuid import UUID, uuid4

import aiofiles

from app.modules.document_management.domain.storage.document_storage import (
    DocumentStorage,
)
from app.modules.document_management.domain.storage.exceptions import (
    StorageConnectionError,
    StorageError,
    StorageObjectNotFoundError,
    StoragePermissionError,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


class LocalDocumentStorage(DocumentStorage):
    """
    Asynchronous local filesystem implementation of DocumentStorage.
    """

    def __init__(self, settings: DocumentStorageSettings) -> None:

        if settings.provider != "local" or settings.local_path is None:
            raise ValueError("LocalDocumentStorage requires local storage settings.")

        self._root_path = settings.local_path.resolve()

    async def _ensure_storage_directory(self) -> None:
        try:
            await asyncio.to_thread(
                self._root_path.mkdir,
                parents=True,
                exist_ok=True,
            )
        except PermissionError as exc:
            raise StoragePermissionError(
                "Permission denied while creating storage directory."
            ) from exc
        except OSError as exc:
            raise StorageConnectionError(
                "Unable to initialize local document storage."
            ) from exc

    def _resolve_path(
        self,
        organization_id: UUID,
        storage_key: str,
    ) -> Path:
        """
        Validate the organization scope and ensure the resolved path
        remains inside the configured storage root.
        """

        if not StorageKeyGenerator.validate_organization_scope(
            organization_id,
            storage_key,
        ):
            raise StoragePermissionError("Invalid document storage reference.")

        candidate = (self._root_path / Path(*storage_key.split("/"))).resolve()

        try:
            candidate.relative_to(self._root_path)
        except ValueError as exc:
            raise StoragePermissionError(
                "Document storage path escapes the storage directory."
            ) from exc

        return candidate

    async def store(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
        content: AsyncIterable[bytes],
        content_type: str | None = None,
    ) -> None:

        target_path = self._resolve_path(
            organization_id,
            storage_key,
        )

        temporary_path = target_path.with_name(f".{target_path.name}.{uuid4().hex}.tmp")

        await self._ensure_storage_directory()

        try:
            await asyncio.to_thread(
                target_path.parent.mkdir,
                parents=True,
                exist_ok=True,
            )

            async with aiofiles.open(temporary_path, "xb") as file:
                async for chunk in content:
                    if not isinstance(chunk, bytes):
                        raise StorageError("Document content must contain bytes.")

                    if chunk:
                        await file.write(chunk)

                await file.flush()

            # Atomically create the final object without overwriting
            # an existing document.
            await asyncio.to_thread(
                os.link,
                temporary_path,
                target_path,
            )

            await asyncio.to_thread(temporary_path.unlink)

        except FileExistsError as exc:
            raise StorageError(
                "A document already exists at this storage reference."
            ) from exc

        except PermissionError as exc:
            raise StoragePermissionError(
                "Permission denied while storing the document."
            ) from exc

        except OSError as exc:
            raise StorageConnectionError(
                "Unable to store the document in local storage."
            ) from exc

        except Exception:
            raise

        finally:
            # Remove incomplete temporary files.
            if await asyncio.to_thread(temporary_path.exists):
                try:
                    await asyncio.to_thread(temporary_path.unlink)
                except OSError:
                    pass

    def retrieve(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> AsyncIterator[bytes]:

        target_path = self._resolve_path(
            organization_id,
            storage_key,
        )

        async def stream() -> AsyncIterator[bytes]:

            try:
                async with aiofiles.open(target_path, "rb") as file:
                    while True:
                        chunk = await file.read(1024 * 1024)

                        if not chunk:
                            break

                        yield chunk

            except FileNotFoundError as exc:
                raise StorageObjectNotFoundError(
                    "Document was not found in local storage."
                ) from exc

            except PermissionError as exc:
                raise StoragePermissionError(
                    "Permission denied while retrieving the document."
                ) from exc

            except OSError as exc:
                raise StorageConnectionError(
                    "Unable to retrieve the document from local storage."
                ) from exc

        return stream()

    async def exists(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> bool:

        target_path = self._resolve_path(
            organization_id,
            storage_key,
        )

        try:
            return await asyncio.to_thread(target_path.is_file)

        except PermissionError as exc:
            raise StoragePermissionError(
                "Permission denied while checking document existence."
            ) from exc

        except OSError as exc:
            raise StorageConnectionError("Unable to check document existence.") from exc

    async def delete(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> None:

        target_path = self._resolve_path(
            organization_id,
            storage_key,
        )

        try:
            await asyncio.to_thread(
                target_path.unlink,
                missing_ok=True,
            )

        except PermissionError as exc:
            raise StoragePermissionError(
                "Permission denied while deleting the document."
            ) from exc

        except OSError as exc:
            raise StorageConnectionError(
                "Unable to delete the document from local storage."
            ) from exc
