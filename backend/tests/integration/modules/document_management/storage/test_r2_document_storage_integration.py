import hashlib
import os
from uuid import uuid4

import pytest

from app.modules.document_management.domain.storage.exceptions import (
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

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_R2_INTEGRATION_TESTS") != "1",
    reason="Real R2 integration tests are disabled.",
)


@pytest.fixture
def storage():
    settings = DocumentStorageSettings.from_environment()

    assert settings.provider == "r2", "R2 integration tests require the R2 provider."

    return R2DocumentStorage(settings)


async def stream_content(content: bytes):
    chunk_size = 1024 * 1024

    for offset in range(0, len(content), chunk_size):
        yield content[offset : offset + chunk_size]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "original_content",
    [
        b"Docket R2 integration test document.",
        b"x" * (9 * 1024 * 1024),
    ],
    ids=["small-document", "disk-spooled-document"],
)
async def test_r2_document_lifecycle(
    storage,
    original_content,
):
    organization_id = uuid4()
    document_id = uuid4()

    storage_key = f"organizations/{organization_id}/documents/{document_id}.pdf"

    try:
        # 1. Verify the object does not exist.

        assert not await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        # 2. Upload the document.

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=stream_content(original_content),
            content_type="application/pdf",
        )

        # 3. Verify the object exists.

        assert await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        # 4. Retrieve the document.

        retrieved_content = bytearray()

        async for chunk in storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        ):
            retrieved_content.extend(chunk)

        assert bytes(retrieved_content) == original_content

        # 5. Verify document integrity.

        original_hash = hashlib.sha256(original_content).hexdigest()

        retrieved_hash = hashlib.sha256(retrieved_content).hexdigest()

        assert original_hash == retrieved_hash

        # 6. Verify overwrite protection.

        with pytest.raises(StorageError):
            await storage.store(
                organization_id=organization_id,
                storage_key=storage_key,
                content=stream_content(b"Unauthorized replacement"),
                content_type="application/pdf",
            )

        # Verify the original document remains unchanged.

        current_content = bytearray()

        async for chunk in storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        ):
            current_content.extend(chunk)

        assert bytes(current_content) == original_content

        # 7. Verify organization isolation.

        with pytest.raises(StoragePermissionError):
            async for _ in storage.retrieve(
                organization_id=uuid4(),
                storage_key=storage_key,
            ):
                pass

        # 8. Delete the document.

        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        # 9. Verify deletion.

        assert not await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        # 10. Verify idempotent deletion.

        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        # 11. Verify deleted documents cannot be retrieved.

        with pytest.raises(StorageObjectNotFoundError):
            async for _ in storage.retrieve(
                organization_id=organization_id,
                storage_key=storage_key,
            ):
                pass

    finally:
        # Cleanup even when an assertion fails.

        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )
