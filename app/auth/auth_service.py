import logging

from botocore.exceptions import BotoCoreError
from sqlalchemy.exc import SQLAlchemyError

from app_exceptions import FailedToUploadS3FileError
from app_exceptions.exceptions import BaseImageValidationError
from app_exceptions.exceptions import UnsupportedClientTypeError
from auth.telegram_avatar import download_telegram_avatar
from auth.verifiers.base import AuthPayload
from auth.verifiers_dispatcher import VerifierDispatcher
from config.auth_bots import ClientType
from core.crud.crud_service import CRUDService
from core.s3 import get_s3_service
from schemas import UserCreateSchema
from schemas import UserSchema

log = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        verifier_dp: VerifierDispatcher,
        crud_service: CRUDService,
    ) -> None:
        self.verifier_dp = verifier_dp
        self.crud = crud_service

    async def auth_user_via_bots(
        self,
        bot_data: AuthPayload,
        auth_schema: ClientType,
    ) -> UserSchema:
        if auth_schema not in list(ClientType):
            log.warning(
                "Unsupported client type: %s",
                auth_schema,
            )
            error_msg = f"Unsupported client type: {auth_schema}"
            raise UnsupportedClientTypeError(error_msg)

        strategy = self.verifier_dp.get(
            auth_schema=auth_schema,
        )
        verified_data = await strategy.verify(
            bot_data,
        )
        user_data = UserCreateSchema.model_validate(
            verified_data,
        )
        user = await self.crud.user.create_or_get_user(
            user_data,
        )

        photo_url = verified_data.get(
            "photo_url",
        )
        if (
            user.avatar_s3_key is None
            and isinstance(
                photo_url,
                str,
            )
            and photo_url
        ):
            await self._import_avatar(
                user,
                photo_url,
            )

        return user

    async def _import_avatar(
        self,
        user: UserSchema,
        photo_url: str,
    ) -> None:
        try:
            image_bytes, image_format = await download_telegram_avatar(photo_url)
            s3_service = await get_s3_service()
            object_key = await s3_service.upload_file(
                image_bytes,
                file_ext=image_format,
                target_dir="avatars",
                content_type=f"image/{image_format}",
            )

            if await self.crud.user.set_avatar_if_missing(
                user.id,
                object_key,
            ):
                user.avatar_s3_key = object_key
            else:
                await s3_service.delete_file(
                    object_key,
                )
        except (
            BaseImageValidationError,
            BotoCoreError,
            FailedToUploadS3FileError,
            SQLAlchemyError,
        ):
            log.warning(
                "Could not import Telegram avatar for user %s",
                user.id,
            )
