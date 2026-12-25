import asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.modules.document_management.infrastructure.storage.cloudflare import (
    R2DocumentStorage,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)


@pytest.fixture
def r2_settings():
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
def r2_client():
    return AsyncMock()


@pytest.fixture
def storage(r2_settings, r2_client, monkeypatch):

    adapter = R2DocumentStorage(r2_settings)

    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=r2_client)
    context.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        adapter,
        "_create_client",
        MagicMock(return_value=context),
    )

    return adapter, r2_client, context


@pytest.mark.asyncio
async def test_cancelled_r2_upload_propagates_cancellation(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    async def cancelled_content():
        yield b"Partial invoice"
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await adapter.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=cancelled_content(),
        )

    # Cancellation happens before the R2 client is opened.
    context.__aenter__.assert_not_awaited()
    context.__aexit__.assert_not_awaited()

    # No upload request should be sent.
    client.put_object.assert_not_awaited()


@pytest.mark.asyncio
async def test_cancelled_r2_upload_does_not_become_storage_error(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    async def content():
        yield b"Invoice content"

    client.put_object.side_effect = asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await adapter.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=content(),
        )

    context.__aexit__.assert_awaited_once()


@pytest.mark.asyncio
async def test_cancelled_r2_retrieval_closes_client(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    body = AsyncMock()
    body.__aenter__.return_value = body
    body.__aexit__.return_value = False

    body.read.side_effect = asyncio.CancelledError()

    client.get_object.return_value = {"Body": body}

    stream = adapter.retrieve(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    with pytest.raises(asyncio.CancelledError):
        await anext(stream)

    body.__aexit__.assert_awaited_once()
    context.__aexit__.assert_awaited_once()
