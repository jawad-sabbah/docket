from uuid import uuid4

import pytest

from app.modules.document_management.infrastructure.storage.storage_key_generator import (
    StorageKeyGenerator,
)


@pytest.fixture
def organization_id():
    return uuid4()


@pytest.fixture
def document_id():
    return uuid4()


# ============================================================
# TEST 1: GENERATE PDF STORAGE KEY
# ============================================================


def test_generate_pdf_storage_key(organization_id, document_id):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    expected = f"organizations/{organization_id}/documents/{document_id}.pdf"

    assert key == expected


# ============================================================
# TEST 2: GENERATE IMAGE STORAGE KEY
# ============================================================


def test_generate_image_storage_key(organization_id, document_id):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.png",
    )

    assert key.endswith(f"{document_id}.png")


# ============================================================
# TEST 3: ORIGINAL FILENAME IS NOT EXPOSED
# ============================================================


def test_original_filename_is_not_in_storage_key(
    organization_id,
    document_id,
):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "confidential_supplier_invoice.pdf",
    )

    assert "confidential_supplier_invoice" not in key


# ============================================================
# TEST 4: DIFFERENT DOCUMENTS HAVE DIFFERENT KEYS
# ============================================================


def test_different_documents_generate_different_keys(organization_id):

    key_one = StorageKeyGenerator.generate(
        organization_id,
        uuid4(),
        "invoice.pdf",
    )

    key_two = StorageKeyGenerator.generate(
        organization_id,
        uuid4(),
        "invoice.pdf",
    )

    assert key_one != key_two


# ============================================================
# TEST 5: DIFFERENT ORGANIZATIONS HAVE DIFFERENT NAMESPACES
# ============================================================


def test_different_organizations_generate_different_keys(document_id):

    organization_one = uuid4()
    organization_two = uuid4()

    key_one = StorageKeyGenerator.generate(
        organization_one,
        document_id,
        "invoice.pdf",
    )

    key_two = StorageKeyGenerator.generate(
        organization_two,
        document_id,
        "invoice.pdf",
    )

    assert key_one != key_two


# ============================================================
# TEST 6: WINDOWS PATH IS NOT INCLUDED
# ============================================================


def test_windows_path_is_not_included(organization_id, document_id):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        r"C:\Users\test\invoice.pdf",
    )

    assert "\\" not in key
    assert key.endswith(f"{document_id}.pdf")


# ============================================================
# TEST 7: EMPTY FILENAME IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "filename",
    ["", "   "],
)
def test_empty_filename_is_rejected(
    organization_id,
    document_id,
    filename,
):

    with pytest.raises(
        ValueError,
        match="Original filename cannot be empty",
    ):
        StorageKeyGenerator.generate(
            organization_id,
            document_id,
            filename,
        )


# ============================================================
# TEST 8: INVALID ORGANIZATION ID IS REJECTED
# ============================================================


def test_invalid_organization_id_is_rejected(document_id):

    with pytest.raises(
        ValueError,
        match="Organization ID must be a UUID",
    ):
        StorageKeyGenerator.generate(
            "invalid-organization",
            document_id,
            "invoice.pdf",
        )


# ============================================================
# TEST 9: INVALID DOCUMENT ID IS REJECTED
# ============================================================


def test_invalid_document_id_is_rejected(organization_id):

    with pytest.raises(
        ValueError,
        match="Document ID must be a UUID",
    ):
        StorageKeyGenerator.generate(
            organization_id,
            "invalid-document",
            "invoice.pdf",
        )


# ============================================================
# TEST 10: ORGANIZATION SCOPE IS VALID
# ============================================================


def test_validate_correct_organization_scope(
    organization_id,
    document_id,
):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    assert StorageKeyGenerator.validate_organization_scope(
        organization_id,
        key,
    )


# ============================================================
# TEST 11: DIFFERENT ORGANIZATION IS REJECTED
# ============================================================


def test_reject_different_organization_scope(
    organization_id,
    document_id,
):

    key = StorageKeyGenerator.generate(
        organization_id,
        document_id,
        "invoice.pdf",
    )

    assert not StorageKeyGenerator.validate_organization_scope(
        uuid4(),
        key,
    )


# ============================================================
# TEST 12: PATH TRAVERSAL IS REJECTED
# ============================================================


@pytest.mark.parametrize(
    "key",
    [
        "../documents/invoice.pdf",
        "organizations/../documents/invoice.pdf",
        "organizations/org/documents/../../invoice.pdf",
        "organizations/org/documents/folder/invoice.pdf",
    ],
)
def test_reject_invalid_storage_paths(organization_id, key):

    assert not StorageKeyGenerator.validate_organization_scope(
        organization_id,
        key,
    )


# ============================================================
# TEST 13: INVALID DOCUMENT UUID IN KEY IS REJECTED
# ============================================================


def test_reject_invalid_document_uuid_in_key(organization_id):

    key = f"organizations/{organization_id}/documents/not-a-uuid.pdf"

    assert not StorageKeyGenerator.validate_organization_scope(
        organization_id,
        key,
    )


# ============================================================
# TEST 14: INVALID EXTENSION IS REJECTED
# ============================================================


def test_invalid_extension_is_rejected(
    organization_id,
    document_id,
):

    with pytest.raises(
        ValueError,
        match="Document file extension is invalid",
    ):
        StorageKeyGenerator.generate(
            organization_id,
            document_id,
            "invoice.pd!f",
        )
