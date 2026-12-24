from collections.abc import AsyncIterable, AsyncIterator
from uuid import UUID

from app.modules.document_management.domain.storage import (
    DocumentStorage,
    StorageConfigurationError,
    StorageConnectionError,
    StorageError,
    StorageIntegrityError,
    StorageObjectNotFoundError,
    StoragePermissionError,
)

# ============================================================
# TEST 1: STORAGE ERROR BASE CLASS
# ============================================================


def test_storage_error_is_exception():

    assert issubclass(StorageError, Exception)


# ============================================================
# TEST 2: STORAGE EXCEPTIONS INHERIT BASE CLASS
# ============================================================


def test_storage_exceptions_inherit_base_class():

    exceptions = [
        StorageConnectionError,
        StorageObjectNotFoundError,
        StoragePermissionError,
        StorageIntegrityError,
        StorageConfigurationError,
    ]

    for exception in exceptions:
        assert issubclass(exception, StorageError)


# ============================================================
# TEST 3: STORAGE EXCEPTIONS CAN BE RAISED
# ============================================================


def test_storage_connection_error_can_be_raised():

    try:
        raise StorageConnectionError("Storage provider unavailable.")
    except StorageError as error:
        assert str(error) == "Storage provider unavailable."


# ============================================================
# TEST 4: DOCUMENT STORAGE IS A PROTOCOL
# ============================================================


def test_document_storage_is_protocol():

    assert getattr(DocumentStorage, "_is_protocol", False) is True


# ============================================================
# TEST 5: ADAPTER IMPLEMENTS STORAGE CONTRACT
# ============================================================


def test_adapter_implements_storage_contract():

    class FakeDocumentStorage:
        async def store(
            self,
            *,
            organization_id: UUID,
            storage_key: str,
            content: AsyncIterable[bytes],
            content_type: str | None = None,
        ) -> None: ...

        def retrieve(
            self,
            *,
            organization_id: UUID,
            storage_key: str,
        ) -> AsyncIterator[bytes]:
            raise NotImplementedError

        async def exists(
            self,
            *,
            organization_id: UUID,
            storage_key: str,
        ) -> bool: ...

        async def delete(
            self,
            *,
            organization_id: UUID,
            storage_key: str,
        ) -> None: ...

    storage = FakeDocumentStorage()

    assert isinstance(storage, DocumentStorage)


# ============================================================
# TEST 6: INCOMPLETE ADAPTER DOES NOT IMPLEMENT CONTRACT
# ============================================================


def test_incomplete_adapter_does_not_implement_contract():

    class IncompleteStorage:
        async def store(self, **kwargs): ...

    storage = IncompleteStorage()

    assert not isinstance(storage, DocumentStorage)
