from fastapi import APIRouter

from rest.auth_views.user_credentials.authenticate import (
    router as authenticate_credential_router,
)
from rest.auth_views.user_credentials.change_password import (
    router as change_password_router,
)
from rest.auth_views.user_credentials.confirm_email import (
    router as confirm_email_router,
)
from rest.auth_views.user_credentials.create import router as create_credential_router
from rest.auth_views.user_credentials.logout import router as logout_credential_router
from rest.auth_views.user_credentials.resend_email_confirmation import (
    router as resend_email_confirmation_router,
)

router = APIRouter()

router.include_router(
    create_credential_router,
)
router.include_router(
    authenticate_credential_router,
)

router.include_router(
    change_password_router,
)
router.include_router(
    logout_credential_router,
)
router.include_router(
    confirm_email_router,
)
router.include_router(
    resend_email_confirmation_router,
)
