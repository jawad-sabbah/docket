import pytest

from app.modules.identity_organization.domain.services.organization_naming import (
    build_organization_slug_candidate,
    generate_organization_slug,
    normalize_organization_name,
)


# TEST 1: Remove leading and trailing spaces
def test_normalize_organization_name():

    result = normalize_organization_name("  Acme Corporation  ")

    assert result == "Acme Corporation"


# TEST 2: Collapse consecutive spaces
def test_normalize_multiple_spaces():

    result = normalize_organization_name("Acme     Corporation")

    assert result == "Acme Corporation"


# TEST 3: Preserve capitalization
def test_normalize_preserves_capitalization():

    result = normalize_organization_name("DOCKET Technologies")

    assert result == "DOCKET Technologies"


# TEST 4: Empty organization name
def test_normalize_empty_name():

    with pytest.raises(
        ValueError,
        match="Organization name is required.",
    ):
        normalize_organization_name("")


# TEST 5: Whitespace-only organization name
def test_normalize_whitespace_name():

    with pytest.raises(
        ValueError,
        match="Organization name is required.",
    ):
        normalize_organization_name("     ")


# TEST 6: Organization name exceeds maximum length
def test_normalize_name_exceeds_max_length():

    with pytest.raises(
        ValueError,
        match="Organization name must not exceed 150 characters.",
    ):
        normalize_organization_name("A" * 151)


# TEST 7: Maximum organization name length accepted
def test_normalize_maximum_name_length():

    result = normalize_organization_name("A" * 150)

    assert len(result) == 150


# TEST 8: Reject punctuation-only names
def test_normalize_punctuation_only_name():

    with pytest.raises(
        ValueError,
        match="Organization name must contain letters or numbers.",
    ):
        normalize_organization_name("!!!")


# TEST 9: Generate basic slug
def test_generate_organization_slug():

    result = generate_organization_slug("Acme Corporation")

    assert result == "acme-corporation"


# TEST 10: Generate slug with punctuation
def test_generate_slug_with_punctuation():

    result = generate_organization_slug("Acme & Partners!")

    assert result == "acme-partners"


# TEST 11: Generate slug with accented characters
def test_generate_slug_with_accented_characters():

    result = generate_organization_slug("Café Société")

    assert result == "café-société"


# TEST 12: Generate slug with Arabic characters
def test_generate_slug_with_arabic_characters():

    result = generate_organization_slug("شركة الأمل")

    assert result == "شركة-الأمل"


# TEST 13: First slug candidate
def test_first_slug_candidate():

    result = build_organization_slug_candidate(
        "acme-corporation",
        1,
    )

    assert result == "acme-corporation"


# TEST 14: Second slug candidate
def test_second_slug_candidate():

    result = build_organization_slug_candidate(
        "acme-corporation",
        2,
    )

    assert result == "acme-corporation-2"


# TEST 15: Long slug respects maximum length
def test_slug_candidate_maximum_length():

    result = build_organization_slug_candidate(
        "a" * 150,
        2,
    )

    assert len(result) == 100

    assert result.endswith("-2")


# TEST 16: Invalid attempt number
def test_slug_candidate_invalid_attempt():

    with pytest.raises(ValueError):
        build_organization_slug_candidate(
            "acme-corporation",
            0,
        )
