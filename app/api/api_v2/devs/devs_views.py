from contextlib import suppress
from typing import Annotated
from typing import Any

from botocore.exceptions import BotoCoreError
from fastapi import APIRouter
from fastapi import Body
from fastapi import Cookie
from fastapi import HTTPException
from fastapi import status
from fastapi.params import Depends
from fastapi.responses import JSONResponse
from pydantic import HttpUrl
from yarl import URL

from app_exceptions import FailedToUploadS3FileError
from app_exceptions import UserNotFoundError
from app_exceptions.exceptions import BaseImageValidationError
from auth import jwt_helper
from config import settings
from core.crud import GetCRUDService
from core.s3 import GetS3Service
from misc.image.fetch import fetch_image_stream
from misc.image.validate import validate_image_bytes

from .dependencies import create_token_by_user_id
from .dependencies import read_and_parse_csv

router = APIRouter()
HTTPS_PORT = 443


def _is_dev_avatar_url(
    url: URL,
) -> bool:
    return (
        url.scheme == "https"
        and url.raw_host == "avatars.githubusercontent.com"
        and url.port == HTTPS_PORT
        and url.user is None
        and url.password is None
    )


@router.post(
    "/token/decode",
    include_in_schema=settings.run.dev_mode,
)
async def decode_token(
    token: Annotated[
        str | None,
        Cookie(
            alias="access_token",
        ),
    ] = None,
) -> dict[str, Any]:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is missing",
        )

    try:
        return await jwt_helper.decode_jwt(token)
    except HTTPException as he:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=he.detail,
        ) from he


@router.post(
    "/token/{user_id}",
    include_in_schema=settings.run.dev_mode,
)
async def create_token(
    user_id: int,  # noqa: ARG001
    jwt_token: Annotated[
        dict[str, Any],
        Depends(create_token_by_user_id),
    ],
) -> JSONResponse:

    response = JSONResponse(
        content=jwt_token,
        status_code=status.HTTP_201_CREATED,
    )
    response.set_cookie(
        key="access_token",
        value=jwt_token["access_token"],
        httponly=True,
        secure=settings.run.auth_cookies_secure,
        samesite="none" if settings.run.auth_cookies_secure else "lax",
        path="/",
        max_age=settings.access_token.lifetime_seconds,
    )
    return response


@router.post(
    "/csv_to_db",
    include_in_schema=settings.run.dev_mode,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(read_and_parse_csv),
    ],
)
async def temp_upload_csv() -> str:
    return "Upload success"


@router.post(
    "/users/me/avatar",
    include_in_schema=settings.run.dev_mode,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dev_avatar(
    photo_url: Annotated[
        HttpUrl,
        Body(
            embed=True,
        ),
    ],
    crud_service: GetCRUDService,
    s3_service: GetS3Service,
    token: Annotated[
        str | None,
        Cookie(
            alias="access_token",
        ),
    ] = None,
) -> dict[str, str]:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is missing",
        )
    decoded = await jwt_helper.decode_jwt(token)
    try:
        user = await crud_service.user.get_by_id_or_uuid(
            decoded["user_id"],
        )
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from exc

    if user.avatar_s3_key:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avatar already exists",
        )

    try:
        data = await fetch_image_stream(
            str(photo_url),
            is_allowed_url=_is_dev_avatar_url,
        )
        file_ext, _ = await validate_image_bytes(data)
    except BaseImageValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Could not load a JPEG or PNG avatar",
        ) from exc

    try:
        key = await s3_service.upload_file(
            data,
            file_ext=file_ext,
            target_dir="avatars",
            content_type=f"image/{file_ext}",
        )
    except (
        FailedToUploadS3FileError,
        BotoCoreError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not upload avatar to S3",
        ) from exc

    if not await crud_service.user.set_avatar_if_missing(
        decoded["user_id"],
        key,
    ):
        with suppress(
            BotoCoreError,
        ):
            await s3_service.delete_file(key)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avatar already exists",
        )

    return {
        "avatar_s3_key": key,
    }
