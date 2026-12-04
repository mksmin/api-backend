from pwdlib import PasswordHash
from sqlalchemy import Row
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app_exceptions.exceptions import CredentialAlreadyExistsError
from app_exceptions.exceptions import EmailNotConfirmedError
from app_exceptions.exceptions import InvalidCurrentPasswordError
from app_exceptions.exceptions import PasswordChangeConflictError
from app_exceptions.exceptions import UserUnavailableError
from core.database import User
from core.database.users import PasswordCredential
from schemas.user_credentials import ChangeUserCredentialsForm
from schemas.user_credentials import CreateCredentialsForm
from schemas.user_credentials import CredentialsReadSchema
from schemas.user_credentials import LoginCredentialsForm

passwords = PasswordHash.recommended()


class CredentialService:
    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    async def authenticate_user(
        self,
        credentials: LoginCredentialsForm,
    ) -> User:
        stmt = (
            select(
                User,
                PasswordCredential,
            )
            .join(
                PasswordCredential,
                PasswordCredential.user_id == User.id,
            )
            .where(
                func.lower(PasswordCredential.email) == credentials.email,
            )
        )

        row: Row[User, PasswordCredential] | None = (
            await self.session.execute(stmt)
        ).one_or_none()
        if row is None:
            raise UserUnavailableError

        user: User = row[0]
        credential: PasswordCredential = row[1]

        if user.deleted_at is not None:
            raise UserUnavailableError

        valid = await run_in_threadpool(
            passwords.verify,
            credentials.password,
            credential.password_hash,
        )
        if not valid:
            raise UserUnavailableError

        if credential.email_verified_at is None:
            raise EmailNotConfirmedError(
                user_id=user.id,
            )

        return user

    async def create_user_credentials(
        self,
        user_id: int,
        user_credentials_in: CreateCredentialsForm,
    ) -> None:
        user = await self.session.get(User, user_id)
        if user is None or user.deleted_at is not None:
            raise UserUnavailableError

        existing = await self.session.get(
            PasswordCredential,
            user_id,
        )
        if existing is not None:
            raise CredentialAlreadyExistsError

        password_hash = await run_in_threadpool(
            passwords.hash,
            user_credentials_in.password,
        )

        self.session.add(
            PasswordCredential(
                user_id=user_id,
                email=user_credentials_in.email,
                password_hash=password_hash,
                email_verified_at=None,
            ),
        )

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise CredentialAlreadyExistsError from exc

    async def get_user_email(
        self,
        user_id: int,
    ) -> CredentialsReadSchema:
        user = await self.session.get(User, user_id)
        if user is None or user.deleted_at is not None:
            raise UserUnavailableError

        stmt = select(
            PasswordCredential.email,
            PasswordCredential.email_verified_at,
        ).where(
            PasswordCredential.user_id == user_id,
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return CredentialsReadSchema(
                email=None,
                email_confirmed=False,
            )

        return CredentialsReadSchema(
            email=row.email,
            email_confirmed=row.email_verified_at is not None,
        )

    async def change_user_password(
        self,
        user_id: int,
        change_password_in: ChangeUserCredentialsForm,
    ) -> None:
        async with self.session.begin():
            user = await self.session.get(User, user_id)
            if user is None or user.deleted_at is not None:
                raise UserUnavailableError

            credential = await self.session.get(
                PasswordCredential,
                user_id,
            )
            if credential is None:
                raise PasswordChangeConflictError

            old_hash = credential.password_hash
            valid: bool = await run_in_threadpool(
                passwords.verify,
                change_password_in.old_password,
                old_hash,
            )
            if not valid:
                raise InvalidCurrentPasswordError

            new_hash = await run_in_threadpool(
                passwords.hash,
                change_password_in.password,
            )
            result = await self.session.execute(
                update(
                    PasswordCredential,
                )
                .where(
                    PasswordCredential.user_id == user_id,
                    PasswordCredential.email == change_password_in.email,
                    PasswordCredential.password_hash == old_hash,
                )
                .values(
                    password_hash=new_hash,
                )
                .returning(
                    PasswordCredential.user_id,
                ),
            )
            if result.scalar_one_or_none() is None:
                raise PasswordChangeConflictError

    async def confirm_email(
        self,
        user_id: int,
        email: str,
    ) -> bool:
        async with self.session.begin():
            active_user_exists = (
                select(
                    User.id,
                )
                .where(
                    User.id == PasswordCredential.user_id,
                    User.deleted_at.is_(None),
                )
                .exists()
            )

            stmt = (
                update(
                    PasswordCredential,
                )
                .where(
                    PasswordCredential.user_id == user_id,
                    PasswordCredential.email == email,
                    PasswordCredential.email_verified_at.is_(None),
                    active_user_exists,
                )
                .values(
                    email_verified_at=func.now(),
                )
                .returning(
                    PasswordCredential.user_id,
                )
            )

            result = await self.session.execute(stmt)
            confirmed_user_id = result.scalar_one_or_none()

        return confirmed_user_id is not None
