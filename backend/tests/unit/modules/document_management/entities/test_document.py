from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.modules.document_management.domain.entities.document import (
    Document,
)
from app.modules.document_management.domain.value_objects.document_status import (
    DocumentStatus,
)

# ============================================================
# HELPER: CREATE DOCUMENT
# ============================================================


def create_document(
    status=DocumentStatus.ACTIVE,
    file_size_bytes=1024,
    original_filename="invoice.pdf",
    storage_key="organizations/org-123/documents/invoice.pdf",
    archived_at=None,
    deleted_at=None,
    deleted_by_membership_id=None,
):

    now = datetime.now(timezone.utc)

    return Document(
        id=uuid4(),
        organization_id=uuid4(),
        uploaded_by_membership_id=uuid4(),
        document_type="invoice",
        original_filename=original_filename,
        mime_type="application/pdf",
        file_size_bytes=file_size_bytes,
        storage_key=storage_key,
        checksum_sha256="a" * 64,
        status=status,
        created_at=now,
        updated_at=now,
        archived_at=archived_at,
        deleted_at=deleted_at,
        deleted_by_membership_id=deleted_by_membership_id,
    )


# ============================================================
# TEST 1: CREATE DOCUMENT SUCCESSFULLY
# ============================================================


def test_create_document():

    document = create_document()

    assert document.id is not None
    assert document.organization_id is not None
    assert document.uploaded_by_membership_id is not None

    assert document.document_type == "invoice"
    assert document.original_filename == "invoice.pdf"
    assert document.mime_type == "application/pdf"
    assert document.file_size_bytes == 1024

    assert document.storage_key is not None
    assert document.checksum_sha256 == "a" * 64

    assert document.status == DocumentStatus.ACTIVE

    assert document.created_at is not None
    assert document.updated_at is not None


# ============================================================
# TEST 2: DOCUMENT PRESERVES ITS ATTRIBUTES
# ============================================================


def test_document_attributes():

    document_id = uuid4()
    organization_id = uuid4()
    membership_id = uuid4()
    now = datetime.now(timezone.utc)

    document = Document(
        id=document_id,
        organization_id=organization_id,
        uploaded_by_membership_id=membership_id,
        document_type="invoice",
        original_filename="supplier_invoice.pdf",
        mime_type="application/pdf",
        file_size_bytes=2048,
        storage_key="documents/invoice-001.pdf",
        checksum_sha256="b" * 64,
        status=DocumentStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )

    assert document.id == document_id
    assert document.organization_id == organization_id
    assert document.uploaded_by_membership_id == membership_id

    assert document.original_filename == "supplier_invoice.pdf"
    assert document.file_size_bytes == 2048

    assert document.status == DocumentStatus.ACTIVE
    assert document.created_at == now
    assert document.updated_at == now


# ============================================================
# TEST 3: DOCUMENT ACCEPTS VALID STRING STATUS
# ============================================================


@pytest.mark.parametrize(
    "status",
    [
        "ACTIVE",
        "ARCHIVED",
        "DELETED",
    ],
)
def test_document_converts_string_status(status):

    document = create_document(status=status)

    assert isinstance(document.status, DocumentStatus)
    assert document.status.value == status


# ============================================================
# TEST 4: DOCUMENT ACCEPTS DOCUMENT STATUS ENUM
# ============================================================


def test_document_accepts_status_enum():

    document = create_document(
        status=DocumentStatus.ARCHIVED,
    )

    assert document.status == DocumentStatus.ARCHIVED


# ============================================================
# TEST 5: INVALID DOCUMENT STATUS IS REJECTED
# ============================================================


def test_document_rejects_invalid_status():

    with pytest.raises(
        ValueError,
        match="Invalid document status.",
    ):
        create_document(status="PROCESSING")


# ============================================================
# TEST 6: NEGATIVE FILE SIZE IS REJECTED
# ============================================================


def test_document_rejects_negative_file_size():

    with pytest.raises(
        ValueError,
        match="Document file size cannot be negative.",
    ):
        create_document(file_size_bytes=-100)


# ============================================================
# TEST 7: ZERO FILE SIZE IS ACCEPTED BY THE ENTITY
# ============================================================


def test_document_accepts_zero_file_size():

    document = create_document(file_size_bytes=0)

    assert document.file_size_bytes == 0


# ============================================================
# TEST 8: EMPTY ORIGINAL FILENAME IS REJECTED
# ============================================================


def test_document_rejects_empty_filename():

    with pytest.raises(
        ValueError,
        match="Original filename cannot be empty.",
    ):
        create_document(original_filename="")


# ============================================================
# TEST 9: WHITESPACE ORIGINAL FILENAME IS REJECTED
# ============================================================


def test_document_rejects_whitespace_filename():

    with pytest.raises(
        ValueError,
        match="Original filename cannot be empty.",
    ):
        create_document(original_filename="   ")


# ============================================================
# TEST 10: EMPTY STORAGE KEY IS REJECTED
# ============================================================


def test_document_rejects_empty_storage_key():

    with pytest.raises(
        ValueError,
        match="Document storage key cannot be empty.",
    ):
        create_document(storage_key="")


# ============================================================
# TEST 11: DOCUMENTS HAVE DISTINCT IDENTIFIERS
# ============================================================


def test_documents_have_distinct_ids():

    document_one = create_document()
    document_two = create_document()

    assert document_one.id != document_two.id


# ============================================================
# TEST 12: DOCUMENT DELETION METADATA IS OPTIONAL
# ============================================================


def test_document_deletion_metadata_defaults_to_none():

    document = create_document()

    assert document.deleted_at is None
    assert document.deleted_by_membership_id is None


# ============================================================
# TEST 13: DOCUMENT PRESERVES DELETION METADATA
# ============================================================


def test_document_preserves_deletion_metadata():

    deleted_at = datetime.now(timezone.utc)
    deleted_by = uuid4()

    document = create_document(
        status=DocumentStatus.DELETED,
        deleted_at=deleted_at,
        deleted_by_membership_id=deleted_by,
    )

    assert document.status == DocumentStatus.DELETED
    assert document.deleted_at == deleted_at
    assert document.deleted_by_membership_id == deleted_by


# ============================================================
# TEST 14: DOCUMENT PRESERVES ARCHIVAL METADATA
# ============================================================


def test_document_preserves_archival_metadata():

    archived_at = datetime.now(timezone.utc)

    document = create_document(
        status=DocumentStatus.ARCHIVED,
        archived_at=archived_at,
    )

    assert document.status == DocumentStatus.ARCHIVED
    assert document.archived_at == archived_at


# ============================================================
# TEST 15: DOCUMENT ATTRIBUTES CAN BE UPDATED
# ============================================================


def test_update_document_attributes():

    document = create_document()

    document.original_filename = "updated_invoice.pdf"

    document.updated_at = datetime.now(timezone.utc)

    assert document.original_filename == "updated_invoice.pdf"
    assert document.updated_at > document.created_at
