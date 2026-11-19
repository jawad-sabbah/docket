from typing import Literal

from pydantic import BaseModel, Field


class RefreshAccessTokenResponse(BaseModel):
    access_token: str = Field(repr=False)

    token_type: Literal["Bearer"] = "Bearer"

    expires_in: int = Field(gt=0)
