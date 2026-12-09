from json import JSONDecodeError
from typing import Any
from typing import TypedDict

import aiohttp
import jwt
from aiohttp_socks import ProxyConnectionError
from aiohttp_socks import ProxyConnector
from aiohttp_socks import ProxyError
from aiohttp_socks import ProxyTimeoutError
from jwt import InvalidTokenError
from jwt import PyJWKSet
from jwt import PyJWKSetError
from pydantic import HttpUrl

from app_exceptions import InvalidSignatureError
from app_exceptions.exceptions import TelegramOIDCUnavailableError
from auth.verifiers.base import AuthStrategy
from auth.verifiers.base import TelegramOIDCPayload
from config import settings


class OIDCFactoryArgs(TypedDict):
    oid_server: HttpUrl | str


class TelegramOIDCVerifier(AuthStrategy[TelegramOIDCPayload]):
    def __init__(
        self,
        oid_server: HttpUrl | str,
    ) -> None:
        self._oid_server = str(oid_server).rstrip("/")
        self._tg_jwks_uri = self._oid_server + "/.well-known/jwks.json"
        self._tg_oid_config_uri = self._oid_server + "/.well-known/openid-configuration"

    @classmethod
    def factory(
        cls,
        *,
        oid_server: HttpUrl | str,
    ) -> "TelegramOIDCVerifier":
        return cls(
            oid_server=oid_server,
        )

    async def _get_jwks(self) -> PyJWKSet:
        proxy = settings.tg.avatar_proxy_url
        try:
            connector = (
                ProxyConnector.from_url(
                    proxy.get_secret_value(),
                    rdns=True,
                )
                if proxy is not None
                else None
            )
            async with (
                aiohttp.ClientSession(
                    connector=connector,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as session,
                session.get(self._tg_jwks_uri) as response,
            ):
                response.raise_for_status()
                data = await response.json()
            if not isinstance(
                data,
                dict,
            ):
                message = "Telegram returned an invalid key set"
                raise TelegramOIDCUnavailableError(message)

            jwks = PyJWKSet.from_dict(data)
        except (
            aiohttp.ClientError,
            ProxyConnectionError,
            ProxyError,
            ProxyTimeoutError,
            TimeoutError,
            JSONDecodeError,
            PyJWKSetError,
        ) as exc:
            message = "Could not load Telegram signing keys"
            raise TelegramOIDCUnavailableError(message) from exc

        return jwks

    async def verify(
        self,
        payload: TelegramOIDCPayload,
    ) -> dict[str, Any]:
        config = settings.bots[payload.bot_name]
        client_id = str(config.client_id)
        tg_access_key = payload.id_token

        try:
            kid = jwt.get_unverified_header(tg_access_key)["kid"]
            jwks = await self._get_jwks()
            signing_key = jwks[kid]
            user_data = jwt.decode(
                tg_access_key,
                key=signing_key,
                algorithms=[
                    signing_key.algorithm_name,
                ],
                audience=client_id,
                issuer=self._oid_server,
            )
        except (
            InvalidTokenError,
            KeyError,
        ) as exc:
            message = "Invalid Telegram ID token"
            raise InvalidSignatureError(message) from exc

        return self.map_to_user(
            user_data,
        )

    @classmethod
    def map_to_user(
        cls,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        name = payload.get("name", "")
        first_name, *last_name_parts = name.split(" ")
        last_name = " ".join(last_name_parts) if last_name_parts else ""
        payload.update(
            first_name=first_name,
            last_name=last_name,
            tg_id=payload.get("id"),
            username=payload.get("preferred_username"),
            photo_url=payload.get("picture"),
        )
        return payload
