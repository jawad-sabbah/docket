from app.modules.document_management.domain.storage.document_storage import (
    DocumentStorage,
)
from app.modules.document_management.domain.storage.exceptions import (
    StorageConfigurationError,
)
from app.modules.document_management.infrastructure.storage.cloudflare.r2_document_storage import (
    R2DocumentStorage,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)
from app.modules.document_management.infrastructure.storage.local.local_document_storage import (
    LocalDocumentStorage,
)


class DocumentStorageFactory:
    """
    Creates the configured document storage provider.
    """

    @staticmethod
    def create(
        settings: DocumentStorageSettings | None = None,
    ) -> DocumentStorage:
        """
        Create a document storage adapter based on configuration.

        Settings can be injected for testing or loaded from
        the existing environment configuration.
        """

        if settings is None:
            settings = DocumentStorageSettings.from_environment()

        if settings.provider == "local":
            return LocalDocumentStorage(settings)

        if settings.provider == "r2":
            return R2DocumentStorage(settings)

        raise StorageConfigurationError(
            f"Unsupported document storage provider: {settings.provider}"
        )
