import asyncio
from uuid import uuid4

import pytest

from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.local import (
    LocalDocumentStorage,
)
from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


@pytest.mark.asyncio
async def test_cancelled_upload_removes_temporary_file(tmp_path):

    organization_id = uuid4()
    document_id = uuid4()

    storage = LocalDocumentStorage(
        DocumentStorageSettings(
            provider="local",
            local_path=tmp_path,
        )
    )

    storage_key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    async def cancelled_content():
        yield b"First part of invoice"
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=cancelled_content(),
        )

    assert not await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    remaining_files = list(tmp_path.rglob("*"))

    assert not any(path.is_file() for path in remaining_files)


@pytest.mark.asyncio
async def test_cancelled_retrieval_closes_stream(
    tmp_path,
):

    organization_id = uuid4()
    document_id = uuid4()

    storage = LocalDocumentStorage(
        DocumentStorageSettings(
            provider="local",
            local_path=tmp_path,
        )
    )

    storage_key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    async def content():
        yield b"Invoice content"

    await storage.store(
        organization_id=organization_id,
        storage_key=storage_key,
        content=content(),
    )

    stream = storage.retrieve(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    await stream.aclose()

    assert await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )
