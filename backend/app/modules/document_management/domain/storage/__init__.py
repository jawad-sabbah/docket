from app.modules.document_management.domain.storage.document_storage import (
    DocumentStorage,
)
from app.modules.document_management.domain.storage.exceptions import (
    StorageConfigurationError,
    StorageConnectionError,
    StorageError,
    StorageIntegrityError,
    StorageObjectNotFoundError,
    StoragePermissionError,
)

__all__ = [
    "DocumentStorage",
    "StorageError",
    "StorageConnectionError",
    "StorageObjectNotFoundError",
    "StoragePermissionError",
    "StorageIntegrityError",
    "StorageConfigurationError",
    "StorageOutcomeUnknownError",
]
