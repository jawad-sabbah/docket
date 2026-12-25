import pytest
from botocore.exceptions import (
    EndpointConnectionError,
    ReadTimeoutError,
)

from app.modules.document_management.domain.storage.exceptions import (
    StorageConnectionError,
    StorageError,
    StorageOutcomeUnknownError,
)


async def content():
    yield b"Invoice content"


# ============================================================
# TEST 1: CONNECTION FAILURE BEFORE UPLOAD
# ============================================================


@pytest.mark.asyncio
async def test_r2_connection_failure_is_mapped(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    client.put_object.side_effect = EndpointConnectionError(
        endpoint_url="https://test.r2.cloudflarestorage.com"
    )

    with pytest.raises(StorageConnectionError):
        await adapter.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=content(),
        )

    client.head_object.assert_not_awaited()


# ============================================================
# TEST 2: UPLOAD SUCCEEDED BUT RESPONSE WAS LOST
# ============================================================


@pytest.mark.asyncio
async def test_r2_upload_succeeded_but_response_was_lost(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    captured_write_id = None

    async def upload_side_effect(**kwargs):
        nonlocal captured_write_id

        captured_write_id = kwargs["Metadata"]["docket-write-id"]

        raise ReadTimeoutError(endpoint_url="https://test.r2.cloudflarestorage.com")

    client.put_object.side_effect = upload_side_effect

    client.head_object.side_effect = lambda **kwargs: {
        "Metadata": {
            "docket-write-id": captured_write_id,
        }
    }

    await adapter.store(
        organization_id=organization_id,
        storage_key=storage_key,
        content=content(),
    )

    assert captured_write_id is not None
    client.head_object.assert_awaited_once()


# ============================================================
# TEST 3: UPLOAD OUTCOME UNKNOWN
# ============================================================


@pytest.mark.asyncio
async def test_r2_upload_outcome_unknown(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    client.put_object.side_effect = ReadTimeoutError(
        endpoint_url="https://test.r2.cloudflarestorage.com"
    )

    client.head_object.side_effect = EndpointConnectionError(
        endpoint_url="https://test.r2.cloudflarestorage.com"
    )

    with pytest.raises(StorageOutcomeUnknownError):
        await adapter.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=content(),
        )


# ============================================================
# TEST 4: DIFFERENT WRITE ID OWNS THE OBJECT
# ============================================================


@pytest.mark.asyncio
async def test_r2_rejects_different_write_id(
    storage,
    organization_id,
    storage_key,
):

    adapter, client, context = storage

    client.put_object.side_effect = ReadTimeoutError(
        endpoint_url="https://test.r2.cloudflarestorage.com"
    )

    client.head_object.return_value = {
        "Metadata": {
            "docket-write-id": "another-upload-id",
        }
    }

    with pytest.raises(StorageError):
        await adapter.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=content(),
        )
