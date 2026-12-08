import asyncio
from collections.abc import Callable

import aiohttp
from aiohttp_socks import ProxyConnectionError
from aiohttp_socks import ProxyConnector
from aiohttp_socks import ProxyError
from aiohttp_socks import ProxyTimeoutError
from fastapi import status
from PIL import Image
from yarl import URL

from app_exceptions.exceptions import ImageFetchError
from app_exceptions.exceptions import ImageFormatError
from app_exceptions.exceptions import ImageSizeError
from misc.image.types import AIOHTTP_TIMEOUT
from misc.image.types import ALLOWED_CONTENT_TYPES
from misc.image.types import MAX_BYTES
from misc.image.types import MAX_DIMENSION

Image.MAX_IMAGE_PIXELS = MAX_DIMENSION * MAX_DIMENSION
MAX_REDIRECTS = 3
REDIRECT_STATUSES = {
    301,
    302,
    303,
    307,
    308,
}


async def fetch_image_stream(
    url: str,
    *,
    is_allowed_url: Callable[
        [URL],
        bool,
    ],
    proxy_url: str | None = None,
) -> bytes:
    try:
        current_url = URL(url)
        connector = (
            ProxyConnector.from_url(
                proxy_url,
                rdns=True,
            )
            if proxy_url is not None
            else None
        )

        async with (
            asyncio.timeout(
                AIOHTTP_TIMEOUT,
            ),
            aiohttp.ClientSession(
                connector=connector,
            ) as session,
        ):
            for _ in range(
                MAX_REDIRECTS + 1,
            ):
                if not is_allowed_url(
                    current_url,
                ):
                    message = "Image URL is not allowed"
                    raise ImageFetchError(message)

                async with session.get(
                    current_url,
                    allow_redirects=False,
                ) as response:
                    if response.status not in REDIRECT_STATUSES:
                        return await _read_image_response(
                            response,
                        )

                    location = response.headers.get("location")
                    if not location:
                        message = "Image redirect has no Location header"
                        raise ImageFetchError(message)

                    current_url = response.url.join(
                        URL(location),
                    )
    except (
        aiohttp.ClientError,
        ProxyConnectionError,
        ProxyError,
        ProxyTimeoutError,
        TimeoutError,
        ValueError,
    ) as exc:
        message = "Failed to fetch image"
        raise ImageFetchError(message) from exc

    message = "Too many image redirects"
    raise ImageFetchError(message)


async def _read_image_response(
    response: aiohttp.ClientResponse,
) -> bytes:
    if response.status != status.HTTP_200_OK:
        message = f"HTTP {response.status}"
        raise ImageFetchError(message)

    content_type = response.headers.get("content-type", "").partition(";")[0]
    content_type = content_type.strip().lower()
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        message = f"Disallowed content type: {content_type}"
        raise ImageFormatError(message)

    content_length = response.content_length
    if content_length is not None and content_length > MAX_BYTES:
        message = "Image is too large"
        raise ImageSizeError(message)

    total = 0
    chunks = []
    async for chunk in response.content.iter_chunked(64 * 1024):
        total += len(chunk)
        if total > MAX_BYTES:
            message = "Image is too large"
            raise ImageSizeError(message)
        chunks.append(chunk)

    data = b"".join(chunks)
    if not data:
        message = "No data received"
        raise ImageFetchError(message)

    return data
