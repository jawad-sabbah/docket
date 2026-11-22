import unicodedata

MAX_ORGANIZATION_NAME_LENGTH = 150
MAX_ORGANIZATION_SLUG_LENGTH = 100


def normalize_organization_name(name: str) -> str:

    if not isinstance(name, str):
        raise ValueError("Organization name must be a string.")

    # Normalize Unicode and whitespace
    normalized_name = unicodedata.normalize("NFKC", name)

    normalized_name = " ".join(normalized_name.split())

    if not normalized_name:
        raise ValueError("Organization name is required.")

    if len(normalized_name) > MAX_ORGANIZATION_NAME_LENGTH:
        raise ValueError("Organization name must not exceed 150 characters.")

    if not any(char.isalnum() for char in normalized_name):
        raise ValueError("Organization name must contain letters or numbers.")

    return normalized_name


def generate_organization_slug(name: str) -> str:

    normalized_name = unicodedata.normalize(
        "NFKC",
        name,
    ).casefold()

    slug_parts = []
    separator_pending = False

    for char in normalized_name:
        if char.isalnum():
            if separator_pending and slug_parts:
                slug_parts.append("-")

            slug_parts.append(char)
            separator_pending = False

        else:
            separator_pending = True

    slug = "".join(slug_parts).strip("-")

    if not slug:
        raise ValueError("Unable to generate organization slug.")

    return slug


def build_organization_slug_candidate(
    base_slug: str,
    attempt: int,
) -> str:

    if attempt < 1:
        raise ValueError("Attempt must be at least 1.")

    suffix = "" if attempt == 1 else f"-{attempt}"

    available_length = MAX_ORGANIZATION_SLUG_LENGTH - len(suffix)

    slug_prefix = base_slug[:available_length].rstrip("-")

    if not slug_prefix:
        raise ValueError("Unable to generate organization slug.")

    return f"{slug_prefix}{suffix}"
