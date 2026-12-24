from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping
from urllib.parse import urlparse

from app.core.config import ROOT_DIR, settings
from app.modules.document_management.domain.storage.exceptions import (
    StorageConfigurationError,
)

# If the provider is local, R2 credentials are unnecessary.
# If the provider is R2, all required credentials must exist before the application can create its storage adapter.


@dataclass(frozen=True)
class DocumentStorageSettings:
    provider: str
    local_path: Path | None = None

    r2_account_id: str | None = None
    r2_bucket_name: str | None = None
    r2_access_key_id: str | None = field(default=None, repr=False)
    r2_secret_access_key: str | None = field(default=None, repr=False)
    r2_endpoint_url: str | None = None
    r2_region: str = "auto"

    @classmethod
    def from_environment(
        cls,
        environment: Mapping[str, str | None] | None = None,
    ) -> "DocumentStorageSettings":
        """
        Build and validate storage settings from the existing
        Docket environment configuration.
        """

        values = settings if environment is None else environment

        provider = (values.get("DOCUMENT_STORAGE_PROVIDER") or "local").strip().lower()

        if provider not in {"local", "r2"}:
            raise StorageConfigurationError(
                f"Unsupported document storage provider: {provider}"
            )

        if provider == "local":
            local_path_value = (
                values.get("DOCUMENT_STORAGE_LOCAL_PATH")
                or "./backend/storage/documents"
            ).strip()

            if not local_path_value:
                raise StorageConfigurationError("Local storage path cannot be empty.")

            local_path = Path(local_path_value)

            if not local_path.is_absolute():
                local_path = ROOT_DIR / local_path

            return cls(
                provider="local",
                local_path=local_path.resolve(),
            )

        account_id = (values.get("DOCUMENT_STORAGE_R2_ACCOUNT_ID") or "").strip()

        bucket_name = (values.get("DOCUMENT_STORAGE_R2_BUCKET_NAME") or "").strip()

        access_key_id = (values.get("DOCUMENT_STORAGE_R2_ACCESS_KEY_ID") or "").strip()

        secret_access_key = (
            values.get("DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY") or ""
        ).strip()

        missing = []

        if not account_id:
            missing.append("DOCUMENT_STORAGE_R2_ACCOUNT_ID")

        if not bucket_name:
            missing.append("DOCUMENT_STORAGE_R2_BUCKET_NAME")

        if not access_key_id:
            missing.append("DOCUMENT_STORAGE_R2_ACCESS_KEY_ID")

        if not secret_access_key:
            missing.append("DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY")

        if missing:
            raise StorageConfigurationError(
                "Missing R2 configuration: " + ", ".join(missing)
            )

        endpoint_url = (values.get("DOCUMENT_STORAGE_R2_ENDPOINT_URL") or "").strip()

        if not endpoint_url:
            endpoint_url = f"https://{account_id}.r2.cloudflarestorage.com"

        parsed_endpoint = urlparse(endpoint_url)

        if (
            parsed_endpoint.scheme != "https"
            or not parsed_endpoint.hostname
            or parsed_endpoint.username
            or parsed_endpoint.password
        ):
            raise StorageConfigurationError(
                "R2 endpoint must be a valid HTTPS URL without embedded credentials."
            )

        region = (values.get("DOCUMENT_STORAGE_R2_REGION") or "auto").strip()

        if not region:
            raise StorageConfigurationError("R2 region cannot be empty.")

        return cls(
            provider="r2",
            r2_account_id=account_id,
            r2_bucket_name=bucket_name,
            r2_access_key_id=access_key_id,
            r2_secret_access_key=secret_access_key,
            r2_endpoint_url=endpoint_url,
            r2_region=region,
        )
