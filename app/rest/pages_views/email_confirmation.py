from typing import Annotated

from fastapi import APIRouter
from fastapi import status
from fastapi.params import Depends
from fastapi.requests import Request
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse
from fastapi_csrf_protect import CsrfProtect

from auth.csrf_helper import get_or_create_login_csrf
from auth.pending_email_confirmation import get_pending_email_confirmation_user_id
from paths_constants import templates

router = APIRouter()


@router.get(
    "/confirm-email",
    name="pages:confirm-email",
    response_class=HTMLResponse,
)
async def email_confirmation_page(
    request: Request,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="auth/confirm_email.html",
        context={},
        headers={
            "Cache-Control": "no-store",
        },
    )


@router.get(
    "/login/confirm-email",
    name="auth:email-confirmation-pending",
    response_model=None,
)
async def pending_email_confirmation_page(
    request: Request,
    csrf_protect: Annotated[
        CsrfProtect,
        Depends(),
    ],
) -> HTMLResponse | RedirectResponse:
    user_id = get_pending_email_confirmation_user_id(request)
    if user_id is None:
        return RedirectResponse(
            url=request.url_for(
                "auth:login",
            ),
            status_code=status.HTTP_303_SEE_OTHER,
            headers={
                "Cache-Control": "no-store",
            },
        )

    csrf_token, signed_token = get_or_create_login_csrf(
        request,
        csrf_protect,
    )

    response = templates.TemplateResponse(
        request=request,
        name="auth/pending_email_confirmation.html",
        context={
            "csrf_token": csrf_token,
        },
        headers={
            "Cache-Control": "no-store",
        },
    )

    if signed_token is not None:
        csrf_protect.set_csrf_cookie(
            signed_token,
            response,
        )

    return response
