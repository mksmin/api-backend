import asyncio
import logging
from typing import Annotated

from aiormq import AMQPException
from aiormq import ChannelInvalidStateError
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import status
from fastapi.params import Depends
from fastapi.responses import JSONResponse
from faststream.rabbit import RabbitBroker

from app_exceptions.exceptions import UserUnavailableError
from auth.csrf_helper import require_auth_csrf
from auth.pending_email_confirmation import require_pending_email_confirmation_csrf
from config import settings
from core.crud import GetCRUDService
from core.crud.crud_service import CRUDService
from misc.email_confirmation import build_email_confirmation_task
from misc.email_publisher import publish_email_task
from misc.rabbitmq_broker import GetRabbitBroker

router = APIRouter()
log = logging.getLogger(__name__)


async def _queue_email_confirmation(
    user_id: int,
    crud_service: CRUDService,
    broker: RabbitBroker,
) -> JSONResponse:
    try:
        credentials = await crud_service.user_credential.get_user_email(
            user_id,
        )
    except UserUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if credentials.email is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="email_not_set",
        )

    if credentials.email_confirmed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="email_already_confirmed",
        )

    task = build_email_confirmation_task(
        user_id=user_id,
        email=str(
            credentials.email,
        ),
        config=settings.email_confirmation,
    )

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
        log.warning(
            "Confirmation email resend failed: user_id=%s task_id=%s error_type=%s",
            user_id,
            task.id,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="email_confirmation_unavailable",
        ) from exc

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={
            "confirmation_email_queued": True,
        },
    )


@router.post(
    "/resend-email-confirmation",
    name="user:resend-email-confirmation",
    status_code=status.HTTP_202_ACCEPTED,
)
async def resend_email_confirmation(
    user_id: Annotated[
        int,
        Depends(
            require_auth_csrf,
        ),
    ],
    crud_service: GetCRUDService,
    broker: GetRabbitBroker,
) -> JSONResponse:
    return await _queue_email_confirmation(
        user_id=user_id,
        crud_service=crud_service,
        broker=broker,
    )


@router.post(
    "/login/resend-email-confirmation",
    name="user:resend-pending-email-confirmation",
    status_code=status.HTTP_202_ACCEPTED,
)
async def resend_pending_email_confirmation(
    user_id: Annotated[
        int,
        Depends(
            require_pending_email_confirmation_csrf,
        ),
    ],
    crud_service: GetCRUDService,
    broker: GetRabbitBroker,
) -> JSONResponse:
    return await _queue_email_confirmation(
        user_id=user_id,
        crud_service=crud_service,
        broker=broker,
    )
