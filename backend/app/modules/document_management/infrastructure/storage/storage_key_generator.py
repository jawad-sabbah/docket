import re
from pathlib import PurePosixPath
from uuid import UUID


class StorageKeyGenerator:
    """
    Generates and validates organization-scoped document storage keys.
    """

    _SAFE_EXTENSION_PATTERN = re.compile(r"^\.[a-zA-Z0-9]{1,10}$")

    @classmethod
    def generate(
        cls,
        organization_id: UUID,
        document_id: UUID,
        original_filename: str,
    ) -> str:
        """
        Generate a unique storage key for a document.

        The original filename is used only to extract a safe extension.
        It is never included in the storage path.
        """

        if not isinstance(organization_id, UUID):
            raise ValueError("Organization ID must be a UUID.")

        if not isinstance(document_id, UUID):
            raise ValueError("Document ID must be a UUID.")

        if not original_filename or not original_filename.strip():
            raise ValueError("Original filename cannot be empty.")

        # Normalize Windows and Unix path separators.
        normalized_filename = original_filename.replace("\\", "/")

        # Extract only the filename extension.
        extension = PurePosixPath(normalized_filename).suffix.lower()

        if extension and not cls._SAFE_EXTENSION_PATTERN.fullmatch(extension):
            raise ValueError("Document file extension is invalid.")

        return f"organizations/{organization_id}/documents/{document_id}{extension}"

    @staticmethod
    def validate_organization_scope(
        organization_id: UUID,
        storage_key: str,
    ) -> bool:
        """
        Validate the structure and organization ownership of a storage key.
        """

        if not isinstance(organization_id, UUID):
            return False

        if not isinstance(storage_key, str):
            return False

        parts = storage_key.split("/")

        if len(parts) != 4:
            return False

        if parts[0] != "organizations":
            return False

        if parts[1] != str(organization_id):
            return False

        if parts[2] != "documents":
            return False

        filename = parts[3]

        if not filename:
            return False

        # Reject path traversal and nested paths.
        if filename in {".", ".."} or "\\" in filename:
            return False

        document_name = PurePosixPath(filename).stem
        extension = PurePosixPath(filename).suffix

        if not document_name:
            return False

        try:
            UUID(document_name)
        except ValueError:
            return False

        if extension and not StorageKeyGenerator._SAFE_EXTENSION_PATTERN.fullmatch(
            extension
        ):
            return False

        return True
