from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.document_management.domain.value_objects.document_status import (
    DocumentStatus,
)


@dataclass
class Document:
    id: UUID
    organization_id: UUID
    uploaded_by_membership_id: UUID

    document_type: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    storage_key: str
    checksum_sha256: str

    status: DocumentStatus

    created_at: datetime
    updated_at: datetime

    archived_at: datetime | None = None
    deleted_at: datetime | None = None
    deleted_by_membership_id: UUID | None = None

    def __post_init__(self):
        self.status = self._normalize_status(self.status)

        if self.file_size_bytes < 0:
            raise ValueError("Document file size cannot be negative.")

        if not self.original_filename.strip():
            raise ValueError("Original filename cannot be empty.")

        if not self.storage_key.strip():
            raise ValueError("Document storage key cannot be empty.")

    @staticmethod
    def _normalize_status(
        status: DocumentStatus | str,
    ) -> DocumentStatus:

        if isinstance(status, DocumentStatus):
            return status

        try:
            return DocumentStatus(status)

        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid document status.") from exc
