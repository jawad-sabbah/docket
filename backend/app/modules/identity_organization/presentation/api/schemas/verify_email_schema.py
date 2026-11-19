from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=1,
        max_length=512,
        repr=False,
    )


class VerifyEmailResponse(BaseModel):
    user_id: UUID
    email: str
    email_verified_at: datetime
