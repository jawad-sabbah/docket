import asyncio
from collections.abc import AsyncIterable, AsyncIterator
from tempfile import SpooledTemporaryFile
from uuid import UUID

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from botocore.exceptions import BotoCoreError, ClientError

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


class R2DocumentStorage(DocumentStorage):
    """
    Asynchronous Cloudflare R2 document storage adapter.
    """

    SPOOL_MEMORY_LIMIT = 8 * 1024 * 1024
    DOWNLOAD_CHUNK_SIZE = 1024 * 1024

    def __init__(
        self,
        settings: DocumentStorageSettings,
    ) -> None:

        if settings.provider != "r2":
            raise ValueError("R2DocumentStorage requires R2 storage settings.")

        if not all(
            [
                settings.r2_bucket_name,
                settings.r2_endpoint_url,
                settings.r2_access_key_id,
                settings.r2_secret_access_key,
            ]
        ):
            raise ValueError("R2 storage configuration is incomplete.")

        self._bucket_name = settings.r2_bucket_name
        self._session = get_session()

        self._client_options = {
            "endpoint_url": settings.r2_endpoint_url,
            "region_name": settings.r2_region,
            "aws_access_key_id": settings.r2_access_key_id,
            "aws_secret_access_key": settings.r2_secret_access_key,
            "config": AioConfig(
                signature_version="s3v4",
                connect_timeout=10,
                read_timeout=60,
                retries={
                    "max_attempts": 3,
                    "mode": "standard",
                },
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                s3={
                    "addressing_style": "path",
                    "payload_signing_enabled": False,
                },
            ),
        }

    def _create_client(self):
        return self._session.create_client(
            "s3",
            **self._client_options,
        )

    @staticmethod
    def _validate_key(
        organization_id: UUID,
        storage_key: str,
    ) -> None:

        if not StorageKeyGenerator.validate_organization_scope(
            organization_id,
            storage_key,
        ):
            raise StoragePermissionError("Invalid document storage reference.")

    @staticmethod
    def _is_not_found(error: ClientError) -> bool:

        code = str(error.response.get("Error", {}).get("Code", ""))

        if code == "NoSuchBucket":
            return False

        return code in {
            "NoSuchKey",
            "NotFound",
            "404",
        }

    @classmethod
    def _map_client_error(
        cls,
        error: ClientError,
        operation: str,
    ) -> StorageError:

        code = str(error.response.get("Error", {}).get("Code", ""))

        status = error.response.get("ResponseMetadata", {}).get("HTTPStatusCode")

        if cls._is_not_found(error):
            return StorageObjectNotFoundError("Document was not found in R2 storage.")

        if status in {401, 403} or code in {
            "AccessDenied",
            "InvalidAccessKeyId",
            "SignatureDoesNotMatch",
        }:
            return StoragePermissionError("Access to R2 storage was denied.")

        if status == 412 or code == "PreconditionFailed":
            return StorageError("A document already exists at this storage reference.")

        return StorageConnectionError(f"Unable to {operation} document in R2 storage.")

    async def store(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
        content: AsyncIterable[bytes],
        content_type: str | None = None,
    ) -> None:

        self._validate_key(
            organization_id,
            storage_key,
        )

        try:
            with SpooledTemporaryFile(
                max_size=self.SPOOL_MEMORY_LIMIT,
                mode="w+b",
            ) as temporary_file:
                size = 0

                async for chunk in content:
                    if not isinstance(chunk, bytes):
                        raise StorageError("Document content must contain bytes.")

                    if chunk:
                        await asyncio.to_thread(
                            temporary_file.write,
                            chunk,
                        )

                        size += len(chunk)

                await asyncio.to_thread(
                    temporary_file.seek,
                    0,
                )

                async with self._create_client() as client:
                    await client.put_object(
                        Bucket=self._bucket_name,
                        Key=storage_key,
                        Body=temporary_file,
                        ContentLength=size,
                        ContentType=(content_type or "application/octet-stream"),
                        IfNoneMatch="*",
                    )

        except ClientError as exc:
            raise self._map_client_error(
                exc,
                "store",
            ) from exc

        except (BotoCoreError, OSError, asyncio.TimeoutError) as exc:
            raise StorageConnectionError(
                "Unable to store the document in R2 storage."
            ) from exc

    def retrieve(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> AsyncIterator[bytes]:

        self._validate_key(
            organization_id,
            storage_key,
        )

        async def stream() -> AsyncIterator[bytes]:

            try:
                async with self._create_client() as client:
                    response = await client.get_object(
                        Bucket=self._bucket_name,
                        Key=storage_key,
                    )

                    async with response["Body"] as body:
                        while True:
                            chunk = await body.read(self.DOWNLOAD_CHUNK_SIZE)

                            if not chunk:
                                break

                            yield chunk

            except ClientError as exc:
                raise self._map_client_error(
                    exc,
                    "retrieve",
                ) from exc

            except (
                BotoCoreError,
                OSError,
                asyncio.TimeoutError,
            ) as exc:
                raise StorageConnectionError(
                    "Unable to retrieve the document from R2."
                ) from exc

        return stream()

    async def exists(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> bool:

        self._validate_key(
            organization_id,
            storage_key,
        )

        try:
            async with self._create_client() as client:
                await client.head_object(
                    Bucket=self._bucket_name,
                    Key=storage_key,
                )

                return True

        except ClientError as exc:
            if self._is_not_found(exc):
                return False

            raise self._map_client_error(
                exc,
                "check",
            ) from exc

        except (
            BotoCoreError,
            OSError,
            asyncio.TimeoutError,
        ) as exc:
            raise StorageConnectionError(
                "Unable to check document existence in R2."
            ) from exc

    async def delete(
        self,
        *,
        organization_id: UUID,
        storage_key: str,
    ) -> None:

        self._validate_key(
            organization_id,
            storage_key,
        )

        try:
            async with self._create_client() as client:
                await client.delete_object(
                    Bucket=self._bucket_name,
                    Key=storage_key,
                )

        except ClientError as exc:
            if self._is_not_found(exc):
                return

            raise self._map_client_error(
                exc,
                "delete",
            ) from exc

        except (
            BotoCoreError,
            OSError,
            asyncio.TimeoutError,
        ) as exc:
            raise StorageConnectionError(
                "Unable to delete the document from R2."
            ) from exc
