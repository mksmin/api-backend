from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from pydantic import ConfigDict


class UserBase(BaseModel):
    """
    Базовая схема для модели пользователя
    """

    first_name: str | None = None
    last_name: str | None = None
    tg_id: int
    username: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UserCreateSchema(UserBase):
    """
    Схема создания пользователя
    """


class UserReadSchema(UserBase):
    """
    Схема чтения пользователя
    """

    uuid: UUID
    avatar_s3_key: str | None = None
    created_at: datetime


class UserSchema(UserBase):
    """
    Полная схема пользователя для внутреннего использования
    """

    id: int
    uuid: UUID
    avatar_s3_key: str | None = None
    created_at: datetime
    deleted_at: datetime | None = None


class UserCreateModel(UserBase):
    """
    Модель для создания пользователя
    """
