from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import EmailStr
from pydantic import Field


class EmailConfirmationPayload(
    BaseModel,
):
    model_config = ConfigDict(
        extra="forbid",
    )

    user_id: int = Field(
        gt=0,
    )
    email: EmailStr


class EmailConfirmationRequest(
    BaseModel,
):
    model_config = ConfigDict(
        extra="forbid",
    )

    token: str = Field(
        min_length=1,
    )
