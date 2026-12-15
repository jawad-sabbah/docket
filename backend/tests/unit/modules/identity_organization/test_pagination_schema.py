import pytest
from pydantic import ValidationError

from app.modules.identity_organization.presentation.api.schemas.shared.pagination_schema import (
    PaginatedResponse,
    PaginationMetadata,
)

# ============================================================
# TEST 1: VALID PAGINATION METADATA
# ============================================================


def test_pagination_metadata_valid():

    pagination = PaginationMetadata(
        page=1,
        page_size=20,
        total_items=53,
        total_pages=3,
        has_next=True,
        has_previous=False,
    )

    assert pagination.page == 1
    assert pagination.page_size == 20
    assert pagination.total_items == 53
    assert pagination.total_pages == 3
    assert pagination.has_next is True
    assert pagination.has_previous is False


# ============================================================
# TEST 2: PAGE MUST BE POSITIVE
# ============================================================


@pytest.mark.parametrize(
    "page",
    [
        0,
        -1,
    ],
)
def test_pagination_rejects_invalid_page(page):

    with pytest.raises(ValidationError):
        PaginationMetadata(
            page=page,
            page_size=20,
            total_items=53,
            total_pages=3,
            has_next=True,
            has_previous=False,
        )


# ============================================================
# TEST 3: PAGE SIZE MUST BE POSITIVE
# ============================================================


@pytest.mark.parametrize(
    "page_size",
    [
        0,
        -1,
    ],
)
def test_pagination_rejects_invalid_page_size(page_size):

    with pytest.raises(ValidationError):
        PaginationMetadata(
            page=1,
            page_size=page_size,
            total_items=53,
            total_pages=3,
            has_next=True,
            has_previous=False,
        )


# ============================================================
# TEST 4: PAGE SIZE CANNOT EXCEED 100
# ============================================================


def test_pagination_rejects_page_size_above_limit():

    with pytest.raises(ValidationError):
        PaginationMetadata(
            page=1,
            page_size=101,
            total_items=200,
            total_pages=2,
            has_next=True,
            has_previous=False,
        )


# ============================================================
# TEST 5: ZERO ITEMS ARE SUPPORTED
# ============================================================


def test_pagination_supports_empty_results():

    pagination = PaginationMetadata(
        page=1,
        page_size=20,
        total_items=0,
        total_pages=0,
        has_next=False,
        has_previous=False,
    )

    assert pagination.total_items == 0
    assert pagination.total_pages == 0
    assert pagination.has_next is False


# ============================================================
# TEST 6: VALID PAGINATED RESPONSE
# ============================================================


def test_paginated_response_valid():

    response = PaginatedResponse[str](
        items=["member-1", "member-2"],
        pagination=PaginationMetadata(
            page=1,
            page_size=20,
            total_items=2,
            total_pages=1,
            has_next=False,
            has_previous=False,
        ),
    )

    assert response.items == ["member-1", "member-2"]

    assert response.pagination.total_items == 2


# ============================================================
# TEST 7: PAGINATED RESPONSE SERIALIZATION
# ============================================================


def test_paginated_response_serialization():

    response = PaginatedResponse[str](
        items=["member-1"],
        pagination=PaginationMetadata(
            page=2,
            page_size=20,
            total_items=25,
            total_pages=2,
            has_next=False,
            has_previous=True,
        ),
    )

    serialized = response.model_dump(mode="json")

    assert serialized["items"] == ["member-1"]

    assert serialized["pagination"]["page"] == 2

    assert serialized["pagination"]["has_previous"] is True


# ============================================================
# TEST 8: EXTRA PAGINATION FIELDS ARE REJECTED
# ============================================================


def test_pagination_rejects_extra_fields():

    with pytest.raises(ValidationError):
        PaginationMetadata(
            page=1,
            page_size=20,
            total_items=10,
            total_pages=1,
            has_next=False,
            has_previous=False,
            organization_id="unauthorized",
        )
