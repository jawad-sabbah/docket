from pydantic import BaseModel, ConfigDict, Field


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    email: str = Field(
        min_length=1,
        max_length=255,
    )


class ResendVerificationResponse(BaseModel):
    message: str
