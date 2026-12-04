from pydantic import AnyHttpUrl
from pydantic import BaseModel
from pydantic import Field
from pydantic import SecretStr


class EmailConfirmationConfig(
    BaseModel,
):
    base_url: AnyHttpUrl
    secret: SecretStr = Field(
        min_length=32,
    )
    token_ttl_seconds: int = Field(
        default=3600,
        gt=0,
    )
