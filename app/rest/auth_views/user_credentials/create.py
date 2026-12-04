import asyncio
import logging
from typing import Annotated

from aiormq import AMQPException
from aiormq import ChannelInvalidStateError
from fastapi import APIRouter
from fastapi import Depends
from fastapi import Form
from fastapi import HTTPException
from fastapi import status
from fastapi.responses import JSONResponse

from app_exceptions.exceptions import CredentialAlreadyExistsError
from app_exceptions.exceptions import UserUnavailableError
from auth.csrf_helper import require_auth_csrf
from config import settings
from core.crud import GetCRUDService
from misc.email_confirmation import build_email_confirmation_task
from misc.email_publisher import publish_email_task
from misc.rabbitmq_broker import GetRabbitBroker
from schemas.user_credentials import CreateCredentialsForm

router = APIRouter()
log = logging.getLogger(__name__)


@router.post(
    "/create-credentials",
    name="user:create-credentials",
)
async def create_credentials(
    user_credentials_in: Annotated[
        CreateCredentialsForm,
        Form(),
    ],
    user_id: Annotated[
        int,
        Depends(require_auth_csrf),
    ],
    crud_service: GetCRUDService,
    broker: GetRabbitBroker,
) -> JSONResponse:
    task = build_email_confirmation_task(
        user_id=user_id,
        email=str(
            user_credentials_in.email,
        ),
        config=settings.email_confirmation,
    )

    try:
        await crud_service.user_credential.create_user_credentials(
            user_id,
            user_credentials_in,
        )
    except UserUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except CredentialAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Credential already exists or email used",
        ) from exc

    confirmation_email_queued = True

    try:
        async with asyncio.timeout(5.0):
            await publish_email_task(
                broker=broker,
                task=task,
            )
    except (
        AMQPException,
        ChannelInvalidStateError,
        OSError,
    ) as exc:
        confirmation_email_queued = False
        log.warning(
            "Confirmation email publication failed: "
            "user_id=%s task_id=%s error_type=%s",
            user_id,
            task.id,
            type(exc).__name__,
        )

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "id": user_id,
            "email": user_credentials_in.email,
            "email_confirmed": False,
            "confirmation_email_queued": confirmation_email_queued,
        },
    )
