class StorageError(Exception):
    """Base exception for document storage operations."""


class StorageConnectionError(StorageError):
    """Raised when the storage provider cannot be reached."""


class StorageObjectNotFoundError(StorageError):
    """Raised when the requested storage object does not exist."""


class StoragePermissionError(StorageError):
    """Raised when access to a storage object is denied."""


class StorageIntegrityError(StorageError):
    """Raised when document integrity verification fails."""


class StorageConfigurationError(StorageError):
    """Raised when storage configuration is invalid."""


class StorageOutcomeUnknownError(StorageError):
    """Raised when a storage write may have succeeded but confirmation was lost."""
