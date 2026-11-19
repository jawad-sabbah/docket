from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LoginUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=1,
        max_length=255,
    )

    password: str = Field(
        min_length=1,
        max_length=128,
        repr=False,
    )


class LoginUserInfo(BaseModel):
    id: UUID

    full_name: str

    email: str


# what frontend will recive
class LoginUserResponse(BaseModel):
    access_token: str = Field(repr=False)

    token_type: Literal["Bearer"] = "Bearer"

    expires_in: int = Field(gt=0)

    user: LoginUserInfo
