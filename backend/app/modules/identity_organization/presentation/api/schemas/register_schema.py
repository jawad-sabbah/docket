from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RegisterUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        min_length=1,
        max_length=150,
    )

    email: str = Field(
        min_length=1,
        max_length=255,
    )

    password: str = Field(
        min_length=15,
        max_length=128,
        repr=False,
    )


class RegisterUserResponse(BaseModel):
    id: UUID

    full_name: str

    email: str
  
    is_active: bool
  
    email_verified_at: datetime | None

    verification_email_sent: bool