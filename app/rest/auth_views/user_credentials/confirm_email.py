from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import status
from fastapi.responses import Response
from itsdangerous import BadSignature
from itsdangerous import SignatureExpired
from pydantic import ValidationError

from auth.email_confirmation import EmailConfirmationTokens
from config import settings
from core.crud import GetCRUDService
from schemas.email_confirmation import EmailConfirmationRequest

router = APIRouter()


@router.post(
    "/confirm-email",
    name="user:confirm-email",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def confirm_email(
    data: EmailConfirmationRequest,
    crud_service: GetCRUDService,
) -> Response:
    tokens = EmailConfirmationTokens(
        settings.email_confirmation,
    )

    try:
        payload = tokens.read(
            data.token,
        )
    except SignatureExpired as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="email_confirmation_expired",
        ) from exc
    except (
        BadSignature,
        ValidationError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="email_confirmation_invalid",
        ) from exc

    confirmed = await crud_service.user_credential.confirm_email(
        user_id=payload.user_id,
        email=str(
            payload.email,
        ),
    )

    if not confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="email_confirmation_invalid_or_used",
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
