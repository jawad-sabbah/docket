from uuid import uuid4

import pytest

from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.local import (
    LocalDocumentStorage,
)
from app.modules.document_management.infrastructure.storage.storage_factory import (
    DocumentStorageFactory,
)
from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


async def content_stream(content: bytes):
    yield content


async def collect_content(stream):
    result = bytearray()

    async for chunk in stream:
        result.extend(chunk)

    return bytes(result)


@pytest.mark.asyncio
async def test_local_storage_factory_lifecycle(tmp_path):

    organization_id = uuid4()
    document_id = uuid4()

    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    storage = DocumentStorageFactory.create(settings)

    assert isinstance(storage, LocalDocumentStorage)

    storage_key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    original_content = b"Docket local integration test invoice"

    await storage.store(
        organization_id=organization_id,
        storage_key=storage_key,
        content=content_stream(original_content),
        content_type="application/pdf",
    )

    assert await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    retrieved_content = await collect_content(
        storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        )
    )

    assert retrieved_content == original_content

    await storage.delete(
        organization_id=organization_id,
        storage_key=storage_key,
    )

    assert not await storage.exists(
        organization_id=organization_id,
        storage_key=storage_key,
    )
