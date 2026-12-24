import pytest

from app.core.config import ROOT_DIR
from app.modules.document_management.domain.storage.exceptions import (
    StorageConfigurationError,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)

# ============================================================
# TEST 1: DEFAULT PROVIDER IS LOCAL
# ============================================================


def test_default_provider_is_local():

    config = DocumentStorageSettings.from_environment({})

    assert config.provider == "local"


# ============================================================
# TEST 2: LOCAL STORAGE PATH
# ============================================================


def test_local_storage_path():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "local",
            "DOCUMENT_STORAGE_LOCAL_PATH": "./backend/storage/documents",
        }
    )

    expected_path = (ROOT_DIR / "backend/storage/documents").resolve()

    assert config.local_path == expected_path


# ============================================================
# TEST 3: LOCAL PATH IS ABSOLUTE
# ============================================================


def test_local_storage_path_is_absolute():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "local",
            "DOCUMENT_STORAGE_LOCAL_PATH": "./storage/documents",
        }
    )

    assert config.local_path.is_absolute()


# ============================================================
# TEST 4: LOCAL STORAGE DOES NOT REQUIRE R2 CREDENTIALS
# ============================================================


def test_local_storage_does_not_require_r2_credentials():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "local",
        }
    )

    assert config.provider == "local"
    assert config.r2_access_key_id is None
    assert config.r2_secret_access_key is None


# ============================================================
# TEST 5: INVALID PROVIDER IS REJECTED
# ============================================================


def test_invalid_provider_is_rejected():

    with pytest.raises(StorageConfigurationError):
        DocumentStorageSettings.from_environment(
            {
                "DOCUMENT_STORAGE_PROVIDER": "invalid",
            }
        )


# ============================================================
# TEST 6: EMPTY LOCAL PATH IS REJECTED
# ============================================================


def test_empty_local_path_is_rejected():

    with pytest.raises(
        StorageConfigurationError,
        match="Local storage path cannot be empty",
    ):
        DocumentStorageSettings.from_environment(
            {
                "DOCUMENT_STORAGE_PROVIDER": "local",
                "DOCUMENT_STORAGE_LOCAL_PATH": "   ",
            }
        )


# ============================================================
# TEST 7: R2 CONFIGURATION
# ============================================================


def test_r2_configuration():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "r2",
            "DOCUMENT_STORAGE_R2_ACCOUNT_ID": "account123",
            "DOCUMENT_STORAGE_R2_BUCKET_NAME": "docket-documents",
            "DOCUMENT_STORAGE_R2_ACCESS_KEY_ID": "test-access-key",
            "DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY": "test-secret-key",
        }
    )

    assert config.provider == "r2"
    assert config.r2_account_id == "account123"
    assert config.r2_bucket_name == "docket-documents"
    assert config.r2_region == "auto"


# ============================================================
# TEST 8: R2 ENDPOINT IS GENERATED
# ============================================================


def test_r2_endpoint_is_generated():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "r2",
            "DOCUMENT_STORAGE_R2_ACCOUNT_ID": "account123",
            "DOCUMENT_STORAGE_R2_BUCKET_NAME": "docket-documents",
            "DOCUMENT_STORAGE_R2_ACCESS_KEY_ID": "access-key",
            "DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY": "secret-key",
        }
    )

    assert config.r2_endpoint_url == ("https://account123.r2.cloudflarestorage.com")


# ============================================================
# TEST 9: CUSTOM R2 ENDPOINT
# ============================================================


def test_custom_r2_endpoint():

    config = DocumentStorageSettings.from_environment(
        {
            "DOCUMENT_STORAGE_PROVIDER": "r2",
            "DOCUMENT_STORAGE_R2_ACCOUNT_ID": "account123",
            "DOCUMENT_STORAGE_R2_BUCKET_NAME": "docket-documents",
            "DOCUMENT_STORAGE_R2_ACCESS_KEY_ID": "access-key",
            "DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY": "secret-key",
            "DOCUMENT_STORAGE_R2_ENDPOINT_URL": ("https://custom.example.com"),
        }
    )

    assert config.r2_endpoint_url == ("https://custom.example.com")


# ============================================================
# TEST 10: MISSING R2 CREDENTIALS
# ============================================================


def test_missing_r2_credentials():

    with pytest.raises(
        StorageConfigurationError,
        match="Missing R2 configuration",
    ):
        DocumentStorageSettings.from_environment(
            {
                "DOCUMENT_STORAGE_PROVIDER": "r2",
            }
        )


# ============================================================
# TEST 11: INVALID R2 ENDPOINT
# ============================================================


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://example.com",
        "not-a-url",
        "https://user:password@example.com",
    ],
)
def test_invalid_r2_endpoint(endpoint):

    with pytest.raises(
        StorageConfigurationError,
        match="valid HTTPS URL",
    ):
        DocumentStorageSettings.from_environment(
            {
                "DOCUMENT_STORAGE_PROVIDER": "r2",
                "DOCUMENT_STORAGE_R2_ACCOUNT_ID": "account123",
                "DOCUMENT_STORAGE_R2_BUCKET_NAME": "docket-documents",
                "DOCUMENT_STORAGE_R2_ACCESS_KEY_ID": "access-key",
                "DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY": "secret-key",
                "DOCUMENT_STORAGE_R2_ENDPOINT_URL": endpoint,
            }
        )


# ============================================================
# TEST 12: R2 EMPTY REGION IS REJECTED
# ============================================================


def test_empty_r2_region_is_rejected():

    with pytest.raises(
        StorageConfigurationError,
        match="R2 region cannot be empty",
    ):
        DocumentStorageSettings.from_environment(
            {
                "DOCUMENT_STORAGE_PROVIDER": "r2",
                "DOCUMENT_STORAGE_R2_ACCOUNT_ID": "account123",
                "DOCUMENT_STORAGE_R2_BUCKET_NAME": "docket-documents",
                "DOCUMENT_STORAGE_R2_ACCESS_KEY_ID": "access-key",
                "DOCUMENT_STORAGE_R2_SECRET_ACCESS_KEY": "secret-key",
                "DOCUMENT_STORAGE_R2_REGION": "   ",
            }
        )


# ============================================================
# TEST 13: SETTINGS ARE IMMUTABLE
# ============================================================


def test_storage_settings_are_immutable():

    config = DocumentStorageSettings.from_environment({})

    with pytest.raises(AttributeError):
        config.provider = "r2"
