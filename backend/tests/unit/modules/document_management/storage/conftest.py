from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.modules.document_management.infrastructure.storage.cloudflare import (
    R2DocumentStorage,
)
from app.modules.document_management.infrastructure.storage.config import (
    DocumentStorageSettings,
)


@pytest.fixture
def r2_settings():

    return DocumentStorageSettings(
        provider="r2",
        r2_account_id="test-account",
        r2_bucket_name="test-bucket",
        r2_access_key_id="test-access-key",
        r2_secret_access_key="test-secret-key",
        r2_endpoint_url=("https://test-account.r2.cloudflarestorage.com"),
        r2_region="auto",
    )


@pytest.fixture
def organization_id():
    return uuid4()


@pytest.fixture
def storage_key(organization_id):
    return f"organizations/{organization_id}/documents/{uuid4()}.pdf"


@pytest.fixture
def r2_client():
    return AsyncMock()


@pytest.fixture
def storage(r2_settings, r2_client, monkeypatch):

    adapter = R2DocumentStorage(r2_settings)

    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=r2_client)
    context.__aexit__ = AsyncMock(return_value=False)

    monkeypatch.setattr(
        adapter,
        "_create_client",
        MagicMock(return_value=context),
    )

    return adapter, r2_client, context
