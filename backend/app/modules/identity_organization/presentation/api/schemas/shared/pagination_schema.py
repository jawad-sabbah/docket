from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationMetadata(BaseModel):
    """
    Metadata describing a paginated API response.
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)

    page_size: int = Field(ge=1, le=100)

    total_items: int = Field(ge=0)

    total_pages: int = Field(ge=0)

    has_next: bool

    has_previous: bool


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Generic paginated response reusable across API endpoints.
    """

    model_config = ConfigDict(extra="forbid")

    items: list[T]

    pagination: PaginationMetadata
