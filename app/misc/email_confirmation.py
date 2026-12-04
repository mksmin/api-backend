from urllib.parse import urlencode
from urllib.parse import urljoin
from uuid import uuid4

from auth.email_confirmation import EmailConfirmationTokens
from config.email_confirmation import EmailConfirmationConfig
from schemas.email import EmailTask
from schemas.email_confirmation import EmailConfirmationPayload


def build_email_confirmation_task(
    user_id: int,
    email: str,
    config: EmailConfirmationConfig,
) -> EmailTask:
    payload = EmailConfirmationPayload(
        user_id=user_id,
        email=email,
    )

    tokens = EmailConfirmationTokens(config)
    token = tokens.create(payload)

    page_url = urljoin(
        str(
            config.base_url,
        ),
        "/confirm-email",
    )
    fragment = urlencode(
        {
            "token": token,
        },
    )
    confirmation_url = f"{page_url}#{fragment}"

    return EmailTask(
        id=str(
            uuid4(),
        ),
        to=payload.email,
        subject="Подтверди email",
        body=(
            "Чтобы подтвердить адрес электронной почты, "
            "открой ссылку и нажми «Подтвердить email»:\n\n"
            f"{confirmation_url}"
        ),
    )
