import asyncio
from collections.abc import AsyncIterable, AsyncIterator
from tempfile import SpooledTemporaryFile
from uuid import UUID, uuid4

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    IncompleteReadError,
    ReadTimeoutError,
)

from app.modules.document_management.domain.storage.document_storage import (
    DocumentStorage,
)
from app.modules.document_management.domain.storage.exceptions import (
    StorageConnectionError,
    StorageError,
    StorageObjectNotFoundError,
    StorageOutcomeUnknownError,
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

    Features:
    - Organization-scoped object references.
    - Conditional writes to prevent overwrites.
    - Bounded temporary spooling.
    - Asynchronous document retrieval.
    - Upload outcome reconciliation.
    - Safe network failure handling.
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

    # ============================================================
    # CLIENT
    # ============================================================

    def _create_client(self):
        return self._session.create_client(
            "s3",
            **self._client_options,
        )

    # ============================================================
    # ORGANIZATION SCOPE VALIDATION
    # ============================================================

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

    # ============================================================
    # ERROR MAPPING
    # ============================================================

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

        if status == 412 or code in {
            "PreconditionFailed",
            "ConditionalRequestConflict",
        }:
            return StorageError("A document already exists at this storage reference.")

        return StorageConnectionError(f"Unable to {operation} document in R2 storage.")

    # ============================================================
    # UPLOAD RECONCILIATION
    # ============================================================

    async def _reconcile_upload(
        self,
        *,
        client,
        storage_key: str,
        write_id: str,
    ) -> bool | None:
        """
        Determine whether an uncertain upload was committed.

        Returns:
            True:
                The stored object belongs to this upload attempt.

            False:
                An object exists but belongs to another upload.

            None:
                The upload outcome cannot be confirmed.
        """

        try:
            response = await client.head_object(
                Bucket=self._bucket_name,
                Key=storage_key,
            )

        except ClientError as exc:
            if self._is_not_found(exc):
                return None

            # We cannot safely determine the outcome.
            return None

        except (
            BotoCoreError,
            OSError,
            asyncio.TimeoutError,
        ):
            return None

        stored_write_id = response.get("Metadata", {}).get("docket-write-id")

        if stored_write_id == write_id:
            return True

        return False

    # ============================================================
    # STORE DOCUMENT
    # ============================================================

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

        write_id = str(uuid4())

        try:
            with SpooledTemporaryFile(
                max_size=self.SPOOL_MEMORY_LIMIT,
                mode="w+b",
            ) as temporary_file:
                size = 0

                # Prepare the complete document before sending it to R2.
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
                    try:
                        await client.put_object(
                            Bucket=self._bucket_name,
                            Key=storage_key,
                            Body=temporary_file,
                            ContentLength=size,
                            ContentType=(content_type or "application/octet-stream"),
                            IfNoneMatch="*",
                            Metadata={
                                "docket-write-id": write_id,
                            },
                        )

                        return

                    except ClientError as exc:
                        code = str(exc.response.get("Error", {}).get("Code", ""))

                        status = exc.response.get("ResponseMetadata", {}).get(
                            "HTTPStatusCode"
                        )

                        # A conditional-write conflict is a known failure.
                        if status == 412 or code in {
                            "PreconditionFailed",
                            "ConditionalRequestConflict",
                            "412",
                        }:
                            raise StorageError(
                                "A document already exists at this storage reference."
                            ) from exc

                        # A server-side error may have an ambiguous outcome.
                        if status is not None and status >= 500:
                            outcome = await self._reconcile_upload(
                                client=client,
                                storage_key=storage_key,
                                write_id=write_id,
                            )

                            if outcome is True:
                                return

                            if outcome is False:
                                raise StorageError(
                                    "Another upload owns this storage reference."
                                ) from exc

                            raise StorageOutcomeUnknownError(
                                "The document may have been stored, "
                                "but the upload outcome could not be confirmed."
                            ) from exc

                        raise self._map_client_error(
                            exc,
                            "store",
                        ) from exc

                    except (
                        EndpointConnectionError,
                        ConnectTimeoutError,
                    ) as exc:
                        # The connection could not be established.
                        raise StorageConnectionError(
                            "Unable to connect to Cloudflare R2."
                        ) from exc

                    except (
                        ReadTimeoutError,
                        ConnectionClosedError,
                        IncompleteReadError,
                        asyncio.TimeoutError,
                    ) as exc:
                        # The request may have reached R2.
                        outcome = await self._reconcile_upload(
                            client=client,
                            storage_key=storage_key,
                            write_id=write_id,
                        )

                        if outcome is True:
                            return

                        if outcome is False:
                            raise StorageError(
                                "Another upload owns this storage reference."
                            ) from exc

                        raise StorageOutcomeUnknownError(
                            "The document may have been stored, "
                            "but the upload outcome could not be confirmed."
                        ) from exc

                    except BotoCoreError as exc:
                        raise StorageConnectionError(
                            "Unable to communicate with Cloudflare R2."
                        ) from exc

        except (
            StorageError,
            StorageConnectionError,
            StorageOutcomeUnknownError,
        ):
            raise

        except (OSError, asyncio.TimeoutError) as exc:
            raise StorageConnectionError(
                "Unable to prepare the document for R2 storage."
            ) from exc

    # ============================================================
    # RETRIEVE DOCUMENT
    # ============================================================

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

            async with self._create_client() as client:
                try:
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

    # ============================================================
    # CHECK DOCUMENT EXISTENCE
    # ============================================================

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

        async with self._create_client() as client:
            try:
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

    # ============================================================
    # DELETE DOCUMENT
    # ============================================================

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

        async with self._create_client() as client:
            try:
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
