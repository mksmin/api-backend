from typing import Annotated
from typing import Any

from fastapi import Depends
from fastapi.requests import Request

from auth import jwt_helper
from core.crud import GetCRUDService
from core.s3 import GetS3Service
from rest.pages_views.schemas.user_data import UserDataReadSchema


async def get_user_data_by_access_token(
    crud_service: GetCRUDService,
    s3_service: GetS3Service,
    user_id: str = Depends(
        jwt_helper.strict_validate_access_token,
    ),
) -> UserDataReadSchema | None:
    user = await crud_service.user.get_by_id_or_uuid(user_id)
    user_credentials = await crud_service.user_credential.get_user_email(int(user_id))
    photo_url = "/static/media/nonePhoto.png"
    if user.avatar_s3_key:
        photo_url = await s3_service.get_presigned_url(
            user.avatar_s3_key,
        )
    return UserDataReadSchema(
        id=int(user_id),
        tg_id=user.tg_id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username,
        photo_url=photo_url,
        email=user_credentials.email,
        email_confirmed=user_credentials.email_confirmed,
    )


async def return_data_for_user_profile_template(
    request: Request,
    user_data: Annotated[
        UserDataReadSchema | None,
        Depends(get_user_data_by_access_token),
    ],
) -> dict[str, Any]:
    return {
        "request": request,
        "auth_widget": None if user_data else "auth_widget.html",
        "user": user_data.model_dump() if user_data else None,
    }
