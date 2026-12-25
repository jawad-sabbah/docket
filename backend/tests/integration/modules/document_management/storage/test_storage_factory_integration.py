from uuid import uuid4

import pytest

from app.modules.document_management.domain.storage.exceptions import (
    StoragePermissionError,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.storage_factory import (
    DocumentStorageFactory,
)
from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


@pytest.mark.asyncio
async def test_factory_rejects_cross_organization_operations(
    tmp_path,
):

    organization_a = uuid4()
    organization_b = uuid4()
    document_id = uuid4()

    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    storage = DocumentStorageFactory.create(settings)

    storage_key = StorageKeyGenerator.generate(
        organization_a,
        document_id,
        "invoice.pdf",
    )

    async def content():
        yield b"Private invoice content"

    # Create the document for Organization A.
    await storage.store(
        organization_id=organization_a,
        storage_key=storage_key,
        content=content(),
    )

    # Organization B cannot check whether it exists.
    with pytest.raises(StoragePermissionError):
        await storage.exists(
            organization_id=organization_b,
            storage_key=storage_key,
        )

    # Organization B cannot retrieve it.
    with pytest.raises(StoragePermissionError):
        async for _ in storage.retrieve(
            organization_id=organization_b,
            storage_key=storage_key,
        ):
            pass

    # Organization B cannot delete it.
    with pytest.raises(StoragePermissionError):
        await storage.delete(
            organization_id=organization_b,
            storage_key=storage_key,
        )

    # Organization A still owns the original document.
    assert await storage.exists(
        organization_id=organization_a,
        storage_key=storage_key,
    )

    await storage.delete(
        organization_id=organization_a,
        storage_key=storage_key,
    )


@pytest.mark.asyncio
async def test_factory_rejects_invalid_storage_reference(
    tmp_path,
):

    organization_id = uuid4()

    storage = DocumentStorageFactory.create(
        DocumentStorageSettings(
            provider="local",
            local_path=tmp_path,
        )
    )

    invalid_key = f"organizations/{organization_id}/documents/../../outside.pdf"

    with pytest.raises(StoragePermissionError):
        await storage.exists(
            organization_id=organization_id,
            storage_key=invalid_key,
        )
