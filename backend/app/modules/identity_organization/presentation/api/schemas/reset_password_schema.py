from pydantic import BaseModel, ConfigDict, Field


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=1,
        max_length=512,
        repr=False,
    )

    new_password: str = Field(
        min_length=15,
        max_length=128,
        repr=False,
    )


class ResetPasswordResponse(BaseModel):
    message: str


class ValidatePasswordResetTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=1,
        max_length=512,
        repr=False,
    )


class ValidatePasswordResetTokenResponse(BaseModel):
    valid: bool
