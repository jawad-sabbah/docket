import asyncio
from uuid import uuid4

import pytest

from app.modules.document_management.domain.storage.exceptions import (
    StorageError,
    StorageObjectNotFoundError,
    StoragePermissionError,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.local.local_document_storage import (
    LocalDocumentStorage,
)
from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


@pytest.fixture
def organization_id():
    return uuid4()


@pytest.fixture
def document_id():
    return uuid4()


@pytest.fixture
def storage(tmp_path):
    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    return LocalDocumentStorage(settings)


@pytest.fixture
def storage_key(organization_id, document_id):
    return StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )


async def generate_content(*chunks: bytes):
    for chunk in chunks:
        yield chunk


async def collect_content(stream):
    result = bytearray()

    async for chunk in stream:
        result.extend(chunk)

    return bytes(result)


# ============================================================
# TEST 1: STORE DOCUMENT
# ============================================================


def test_store_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=generate_content(
                b"Invoice content ",
                b"part two",
            ),
            content_type="application/pdf",
        )

        assert await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

    asyncio.run(run())


# ============================================================
# TEST 2: RETRIEVE DOCUMENT
# ============================================================


def test_retrieve_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        expected_content = b"Original invoice PDF content"

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=generate_content(expected_content),
        )

        result = await collect_content(
            storage.retrieve(
                organization_id=organization_id,
                storage_key=storage_key,
            )
        )

        assert result == expected_content

    asyncio.run(run())


# ============================================================
# TEST 3: STORE AND RETRIEVE MULTIPLE CHUNKS
# ============================================================


def test_store_and_retrieve_multiple_chunks(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        chunks = [
            b"First chunk ",
            b"Second chunk ",
            b"Third chunk",
        ]

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=generate_content(*chunks),
        )

        result = await collect_content(
            storage.retrieve(
                organization_id=organization_id,
                storage_key=storage_key,
            )
        )

        assert result == b"".join(chunks)

    asyncio.run(run())


# ============================================================
# TEST 4: CHECK NON-EXISTENT DOCUMENT
# ============================================================


def test_exists_returns_false_for_missing_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        result = await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        assert result is False

    asyncio.run(run())


# ============================================================
# TEST 5: RETRIEVE MISSING DOCUMENT
# ============================================================


def test_retrieve_missing_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        with pytest.raises(StorageObjectNotFoundError):
            await collect_content(
                storage.retrieve(
                    organization_id=organization_id,
                    storage_key=storage_key,
                )
            )

    asyncio.run(run())


# ============================================================
# TEST 6: DELETE DOCUMENT
# ============================================================


def test_delete_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=generate_content(b"Invoice content"),
        )

        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        assert not await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

    asyncio.run(run())


# ============================================================
# TEST 7: DELETE MISSING DOCUMENT IS IDEMPOTENT
# ============================================================


def test_delete_missing_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        await storage.delete(
            organization_id=organization_id,
            storage_key=storage_key,
        )

        assert not await storage.exists(
            organization_id=organization_id,
            storage_key=storage_key,
        )

    asyncio.run(run())


# ============================================================
# TEST 8: ORGANIZATION ISOLATION
# ============================================================


def test_reject_different_organization(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        another_organization_id = uuid4()

        with pytest.raises(StoragePermissionError):
            await storage.store(
                organization_id=another_organization_id,
                storage_key=storage_key,
                content=generate_content(b"Invoice"),
            )

    asyncio.run(run())


# ============================================================
# TEST 9: PATH TRAVERSAL IS REJECTED
# ============================================================


def test_reject_path_traversal(
    storage,
    organization_id,
):

    async def run():

        malicious_key = (
            f"organizations/{organization_id}/documents/../../../../outside.pdf"
        )

        with pytest.raises(StoragePermissionError):
            await storage.exists(
                organization_id=organization_id,
                storage_key=malicious_key,
            )

    asyncio.run(run())


# ============================================================
# TEST 10: EXISTING DOCUMENT IS NOT OVERWRITTEN
# ============================================================


def test_store_does_not_overwrite_existing_document(
    storage,
    organization_id,
    storage_key,
):

    async def run():

        await storage.store(
            organization_id=organization_id,
            storage_key=storage_key,
            content=generate_content(b"Original content"),
        )

        with pytest.raises(StorageError):
            await storage.store(
                organization_id=organization_id,
                storage_key=storage_key,
                content=generate_content(b"New content"),
            )

        result = await collect_content(
            storage.retrieve(
                organization_id=organization_id,
                storage_key=storage_key,
            )
        )

        assert result == b"Original content"

    asyncio.run(run())


# ============================================================
# TEST 11: INVALID CONTENT TYPE IS REJECTED
# ============================================================


def test_reject_non_binary_content(
    storage,
    organization_id,
    storage_key,
):

    async def invalid_content():
        yield "not binary"

    async def run():

        with pytest.raises(StorageError):
            await storage.store(
                organization_id=organization_id,
                storage_key=storage_key,
                content=invalid_content(),
            )

    asyncio.run(run())
