from yarl import URL

from config import settings
from misc.image.fetch import fetch_image_stream
from misc.image.validate import validate_image_bytes

HTTPS_PORT = 443


def _is_telegram_photo_url(
    url: URL,
) -> bool:
    host = url.raw_host or ""
    return (
        url.scheme == "https"
        and url.port == HTTPS_PORT
        and url.user is None
        and url.password is None
        and (host == "t.me" or host.endswith(".telesco.pe"))
    )


async def download_telegram_avatar(
    photo_url: str,
) -> tuple[bytes, str]:
    proxy = settings.tg.avatar_proxy_url
    data = await fetch_image_stream(
        photo_url,
        is_allowed_url=_is_telegram_photo_url,
        proxy_url=proxy.get_secret_value() if proxy is not None else None,
    )
    image_format, _ = await validate_image_bytes(data)
    return data, image_format
