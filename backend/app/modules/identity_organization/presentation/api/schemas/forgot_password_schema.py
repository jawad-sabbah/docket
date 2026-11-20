from pydantic import BaseModel, ConfigDict, Field


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # Reject unexpected fields

    email: str = Field(
        min_length=1,
        max_length=255,
    )


class ForgotPasswordResponse(BaseModel):
    message: str
