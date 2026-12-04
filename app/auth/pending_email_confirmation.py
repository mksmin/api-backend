import time
from typing import Annotated

from fastapi import Depends
from fastapi import HTTPException
from fastapi.requests import Request
from fastapi_csrf_protect import CsrfProtect
from starlette import status

SESSION_KEY = "pending_email_confirmation"
SESSION_TTL_SECONDS = 600


def clear_pending_email_confirmation(
    request: Request,
) -> None:
    request.session.pop(
        SESSION_KEY,
        None,
    )


def start_pending_email_confirmation(
    request: Request,
    user_id: int,
) -> None:
    request.session[SESSION_KEY] = {
        "user_id": user_id,
        "issued_at": int(
            time.time(),
        ),
    }


def get_pending_email_confirmation_user_id(
    request: Request,
) -> int | None:
    state = request.session.get(SESSION_KEY)
    if not isinstance(
        state,
        dict,
    ):
        return None

    user_id = state.get("user_id")
    issued_at = state.get("issued_at")

    if (
        not isinstance(
            user_id,
            int,
        )
        or user_id <= 0
        or not isinstance(
            issued_at,
            int,
        )
    ):
        clear_pending_email_confirmation(request)
        return None

    age = (
        int(
            time.time(),
        )
        - issued_at
    )
    if not 0 <= age < SESSION_TTL_SECONDS:
        clear_pending_email_confirmation(request)
        return None

    return user_id


async def require_pending_email_confirmation_csrf(
    request: Request,
    csrf_protect: Annotated[
        CsrfProtect,
        Depends(),
    ],
) -> int:
    user_id = get_pending_email_confirmation_user_id(request)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="email_confirmation_session_expired",
        )

    await csrf_protect.validate_csrf(request)
    return user_id
