import pytest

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
from app.modules.document_management.infrastructure.storage.storage_factory import (
    DocumentStorageFactory,
)

# ============================================================
# TEST 1: FACTORY CREATES LOCAL STORAGE
# ============================================================


def test_factory_creates_local_storage(tmp_path):

    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    storage = DocumentStorageFactory.create(settings)

    assert isinstance(storage, LocalDocumentStorage)


# ============================================================
# TEST 2: FACTORY CREATES R2 STORAGE
# ============================================================


def test_factory_creates_r2_storage():

    settings = DocumentStorageSettings(
        provider="r2",
        r2_account_id="test-account",
        r2_bucket_name="docket-documents",
        r2_access_key_id="test-access-key",
        r2_secret_access_key="test-secret-key",
        r2_endpoint_url=("https://test-account.r2.cloudflarestorage.com"),
        r2_region="auto",
    )

    storage = DocumentStorageFactory.create(settings)

    assert isinstance(storage, R2DocumentStorage)


# ============================================================
# TEST 3: LOCAL STORAGE IMPLEMENTS CONTRACT
# ============================================================


def test_local_storage_implements_contract(tmp_path):

    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    storage = DocumentStorageFactory.create(settings)

    assert isinstance(storage, DocumentStorage)


# ============================================================
# TEST 4: R2 STORAGE IMPLEMENTS CONTRACT
# ============================================================


def test_r2_storage_implements_contract():

    settings = DocumentStorageSettings(
        provider="r2",
        r2_account_id="test-account",
        r2_bucket_name="docket-documents",
        r2_access_key_id="test-access-key",
        r2_secret_access_key="test-secret-key",
        r2_endpoint_url=("https://test-account.r2.cloudflarestorage.com"),
        r2_region="auto",
    )

    storage = DocumentStorageFactory.create(settings)

    assert isinstance(storage, DocumentStorage)


# ============================================================
# TEST 5: FACTORY LOADS ENVIRONMENT CONFIGURATION
# ============================================================


def test_factory_loads_environment_configuration(
    monkeypatch,
    tmp_path,
):

    settings = DocumentStorageSettings(
        provider="local",
        local_path=tmp_path,
    )

    monkeypatch.setattr(
        DocumentStorageSettings,
        "from_environment",
        lambda: settings,
    )

    storage = DocumentStorageFactory.create()

    assert isinstance(storage, LocalDocumentStorage)


# ============================================================
# TEST 6: FACTORY REJECTS UNSUPPORTED PROVIDER
# ============================================================


def test_factory_rejects_unsupported_provider():

    settings = DocumentStorageSettings(
        provider="unsupported",
    )

    with pytest.raises(
        StorageConfigurationError,
        match="Unsupported document storage provider",
    ):
        DocumentStorageFactory.create(settings)
