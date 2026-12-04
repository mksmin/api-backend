from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import EmailStr
from pydantic import field_validator


class EmailTask(
    BaseModel,
):
    model_config = ConfigDict(
        extra="forbid",
    )

    id: str
    to: EmailStr
    subject: str
    body: str

    @field_validator(
        "id",
        "subject",
        "body",
    )
    @classmethod
    def validate_non_blank(
        cls,
        value: str,
    ) -> str:
        if not value.strip():
            message = "Field must not be blank"
            raise ValueError(message)
        return value
