import pytest

from app.modules.document_management.domain.value_objects.document_status import (
    DocumentStatus,
)

# ============================================================
# TEST 1: DOCUMENT STATUS VALUES
# ============================================================


def test_document_status_values():

    assert DocumentStatus.ACTIVE.value == "ACTIVE"
    assert DocumentStatus.ARCHIVED.value == "ARCHIVED"
    assert DocumentStatus.DELETED.value == "DELETED"


# ============================================================
# TEST 2: DOCUMENT STATUS CONTAINS EXACTLY THREE VALUES
# ============================================================


def test_document_status_contains_three_values():

    assert len(DocumentStatus) == 3


# ============================================================
# TEST 3: DOCUMENT STATUS CONVERSION
# ============================================================


@pytest.mark.parametrize(
    "value, expected",
    [
        ("ACTIVE", DocumentStatus.ACTIVE),
        ("ARCHIVED", DocumentStatus.ARCHIVED),
        ("DELETED", DocumentStatus.DELETED),
    ],
)
def test_document_status_conversion(value, expected):

    assert DocumentStatus(value) == expected


# ============================================================
# TEST 4: INVALID STATUS IS REJECTED
# ============================================================


def test_invalid_document_status():

    with pytest.raises(ValueError):
        DocumentStatus("PROCESSING")
