from itsdangerous import URLSafeTimedSerializer

from config.email_confirmation import EmailConfirmationConfig
from schemas.email_confirmation import EmailConfirmationPayload


class EmailConfirmationTokens:
    def __init__(
        self,
        config: EmailConfirmationConfig,
    ) -> None:
        self.serializer = URLSafeTimedSerializer(
            secret_key=config.secret.get_secret_value(),
            salt="email-confirmation",
        )
        self.ttl_seconds = config.token_ttl_seconds

    def create(
        self,
        payload: EmailConfirmationPayload,
    ) -> str:
        return self.serializer.dumps(
            payload.model_dump(
                mode="json",
            ),
        )

    def read(
        self,
        token: str,
    ) -> EmailConfirmationPayload:
        data = self.serializer.loads(
            token,
            max_age=self.ttl_seconds,
        )
        return EmailConfirmationPayload.model_validate(data)
