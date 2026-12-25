import asyncio
import os
from uuid import uuid4

import pytest

from app.modules.document_management.domain.storage.exceptions import (
    StorageError,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.storage_factory import (
    DocumentStorageFactory,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_R2_INTEGRATION_TESTS") != "1",
    reason="Real R2 integration tests are disabled.",
)


@pytest.mark.asyncio
async def test_concurrent_writes_do_not_overwrite_each_other():

    settings = DocumentStorageSettings.from_environment()

    assert settings.provider == "r2"

    storage = DocumentStorageFactory.create(settings)

    organization_id = uuid4()
    document_id = uuid4()

    storage_key = f"organizations/{organization_id}/documents/{document_id}.pdf"

    content_a = b"Original invoice content from employee A"
    content_b = b"Different invoice content from employee B"

    ready_count = 0
    ready_lock = asyncio.Lock()
    both_ready = asyncio.Event()

    async def synchronized_content(content: bytes):
        nonlocal ready_count

        async with ready_lock:
            ready_count += 1

            if ready_count == 2:
                both_ready.set()

        await both_ready.wait()

        yield content

    try:
        results = await asyncio.gather(
            storage.store(
                organization_id=organization_id,
                storage_key=storage_key,
                content=synchronized_content(content_a),
                content_type="application/pdf",
            ),
            storage.store(
                organization_id=organization_id,
                storage_key=storage_key,
                content=synchronized_content(content_b),
                content_type="application/pdf",
            ),
            return_exceptions=True,
        )

        successes = [result for result in results if result is None]

        failures = [result for result in results if isinstance(result, Exception)]

        # Exactly one upload must succeed.
        assert len(successes) == 1

        # The other upload must fail safely.
        assert len(failures) == 1
        assert isinstance(failures[0], StorageError)

        # The stored object must contain one complete original payload.
        retrieved_content = bytearray()

        async for chunk in storage.retrieve(
            organization_id=organization_id,
            storage_key=storage_key,
        ):
            retrieved_content.extend(chunk)

        assert bytes(retrieved_content) in {
            content_a,
            content_b,
        }

    finally:
        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )
