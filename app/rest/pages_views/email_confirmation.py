from fastapi import APIRouter
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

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
