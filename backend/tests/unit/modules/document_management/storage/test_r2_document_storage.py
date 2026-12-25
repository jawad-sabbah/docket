from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from app.modules.document_management.domain.storage.exceptions import (
    StorageConnectionError,
    StorageError,
    StorageObjectNotFoundError,
    StoragePermissionError,
)
from app.modules.document_management.infrastructure.storage.cloudflare import (
    R2DocumentStorage,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)


@pytest.fixture
def settings():
    return DocumentStorageSettings(
        provider="r2",
        r2_account_id="test-account",
        r2_bucket_name="test-bucket",
        r2_access_key_id="test-access-key",
        r2_secret_access_key="test-secret-key",
        r2_endpoint_url=("https://test-account.r2.cloudflarestorage.com"),
        r2_region="auto",
    )


@pytest.fixture
def organization_id():
    return uuid4()


@pytest.fixture
def storage_key(organization_id):
    return f"organizations/{organization_id}/documents/{uuid4()}.pdf"


@pytest.fixture
def client():
    return AsyncMock()


@pytest.fixture
def storage(settings, client, monkeypatch):
    adapter = R2DocumentStorage(settings)

    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=client)
    context.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        adapter,
        "_create_client",
        MagicMock(return_value=context),
    )

    return adapter


async def document_content():
    yield b"Test document "
    yield b"content"


def create_client_error(code, status, operation):
    return ClientError(
        {
            "Error": {
                "Code": code,
                "Message": "Test error",
            },
            "ResponseMetadata": {
                "HTTPStatusCode": status,
            },
        },
        operation,
    )


# T01 - Valid configuration


def test_initialize_r2_storage(settings):
    storage = R2DocumentStorage(settings)

    assert storage._bucket_name == "test-bucket"


# T02 - Invalid provider


def test_invalid_storage_provider(settings):
    invalid_settings = MagicMock()
    invalid_settings.provider = "local"

    with pytest.raises(ValueError):
        R2DocumentStorage(invalid_settings)


# T03 - Store document


@pytest.mark.asyncio
async def test_store_document(storage, client, organization_id, storage_key):
    async def capture_upload(**kwargs):
        assert kwargs["Body"].read() == b"Test document content"

    client.put_object.side_effect = capture_upload

    await storage.store(
        organization_id=organization_id,
        storage_key=storage_key,
        content=document_content(),
        content_type="application/pdf",
    )

    client.put_object.assert_awaited_once()

    arguments = client.put_object.call_args.kwargs

    assert arguments["Bucket"] == "test-bucket"
    assert arguments["Key"] == storage_key
    assert arguments["ContentType"] == "application/pdf"
    assert arguments["ContentLength"] == 21
    assert arguments["IfNoneMatch"] == "*"


# T04 - Duplicate document


@pytest.mark.asyncio
async def test_store_duplicate_document(storage, client, organization_id, storage_key):
    client.put_object.side_effect = create_client_error(
        "PreconditionFailed",
        412,
        "PutObject",
    )

    with pytest.raises(StorageError):
        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=document_content(),
        )


# T05 - Retrieve document


@pytest.mark.asyncio
async def test_retrieve_document(storage, client, organization_id, storage_key):
    body = AsyncMock()

    body.__aenter__.return_value = body
    body.__aexit__.return_value = False

    body.read.side_effect = [
        b"Test document ",
        b"content",
        b"",
    ]

    client.get_object.return_value = {
        "Body": body,
    }

    result = b""

    async for chunk in storage.retrieve(
        organization_id=organization_id,
        storage_key=storage_key,
    ):
        result += chunk

    assert result == b"Test document content"

    client.get_object.assert_awaited_once_with(
        Bucket="test-bucket",
        Key=storage_key,
    )

    body.__aexit__.assert_awaited_once()


# T06 - Retrieve missing document


@pytest.mark.asyncio
async def test_retrieve_missing_document(storage, client, organization_id, storage_key):
    client.get_object.side_effect = create_client_error(
        "NoSuchKey",
        404,
        "GetObject",
    )

    with pytest.raises(StorageObjectNotFoundError):
        async for _ in storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        ):
            pass


# T07 - Existing document


@pytest.mark.asyncio
async def test_existing_document(storage, client, organization_id, storage_key):
    result = await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    assert result is True

    client.head_object.assert_awaited_once_with(
        Bucket="test-bucket",
        Key=storage_key,
    )


# T08 - Missing document


@pytest.mark.asyncio
async def test_missing_document(storage, client, organization_id, storage_key):
    client.head_object.side_effect = create_client_error(
        "404",
        404,
        "HeadObject",
    )

    result = await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    assert result is False


# T09 - Delete document


@pytest.mark.asyncio
async def test_delete_document(storage, client, organization_id, storage_key):
    await storage.delete(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    client.delete_object.assert_awaited_once_with(
        Bucket="test-bucket",
        Key=storage_key,
    )


# T10 - Delete missing document


@pytest.mark.asyncio
async def test_delete_missing_document(storage, client, organization_id, storage_key):
    client.delete_object.side_effect = create_client_error(
        "NoSuchKey",
        404,
        "DeleteObject",
    )

    await storage.delete(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    client.delete_object.assert_awaited_once()


# T11 - Cross-organization upload


@pytest.mark.asyncio
async def test_cross_organization_store(storage, client, storage_key):
    with pytest.raises(StoragePermissionError):
        await storage.store(
            organization_id=uuid4(),
            storage_key=storage_key,
            content=document_content(),
        )

    client.put_object.assert_not_called()


# T12 - Cross-organization retrieval


@pytest.mark.asyncio
async def test_cross_organization_retrieve(storage, client, storage_key):
    with pytest.raises(StoragePermissionError):
        async for _ in storage.retrieve(
            organization_id=uuid4(),
            storage_key=storage_key,
        ):
            pass

    client.get_object.assert_not_called()


# T13 - Cross-organization existence check


@pytest.mark.asyncio
async def test_cross_organization_exists(storage, client, storage_key):
    with pytest.raises(StoragePermissionError):
        await storage.exists(
            organization_id=uuid4(),
            storage_key=storage_key,
        )

    client.head_object.assert_not_called()


# T14 - Cross-organization deletion


@pytest.mark.asyncio
async def test_cross_organization_delete(storage, client, storage_key):
    with pytest.raises(StoragePermissionError):
        await storage.delete(
            organization_id=uuid4(),
            storage_key=storage_key,
        )

    client.delete_object.assert_not_called()


# T15 - Connection failure


@pytest.mark.asyncio
async def test_connection_failure(storage, client, organization_id, storage_key):
    client.head_object.side_effect = EndpointConnectionError(
        endpoint_url="https://test.r2.cloudflarestorage.com"
    )

    with pytest.raises(StorageConnectionError):
        await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )


# T16 - Access denied


@pytest.mark.asyncio
async def test_access_denied(storage, client, organization_id, storage_key):
    client.get_object.side_effect = create_client_error(
        "AccessDenied",
        403,
        "GetObject",
    )

    with pytest.raises(StoragePermissionError):
        async for _ in storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        ):
            pass
