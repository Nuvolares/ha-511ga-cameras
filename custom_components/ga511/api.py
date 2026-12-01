"""Small client for the public 511GA camera endpoints used by the 511ga.org map."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import aiohttp

from .const import BASE_URL, REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)

_USER_AGENT = "Mozilla/5.0 (compatible; HomeAssistant-ga511)"
_BASE_HEADERS = {"User-Agent": _USER_AGENT, "Referer": f"{BASE_URL}/map"}
_XHR_HEADERS = {**_BASE_HEADERS, "Accept": "*/*", "X-Requested-With": "XMLHttpRequest"}
_STREAM_HEADERS = {
    "User-Agent": _USER_AGENT,
    "Accept": "*/*",
    "Origin": BASE_URL,
    "Referer": f"{BASE_URL}/",
}

_TOKEN_PATTERNS = (
    re.compile(r'name="__RequestVerificationToken"[^>]*?value="([^"]+)"'),
    re.compile(r'value="([^"]+)"[^>]*?name="__RequestVerificationToken"'),
)
_ID_PATTERN = re.compile(r"(?:Cctv/|imageId=)(\d+)", re.IGNORECASE)


class Ga511Error(Exception):
    """Raised when 511GA returns something unusable."""


def parse_camera_id(value: str) -> str | None:
    """Accept a bare id or any 511GA URL containing it (…/map/Cctv/22980, ?imageId=22980)."""
    value = value.strip()
    if value.isdigit():
        return value
    match = _ID_PATTERN.search(value)
    return match.group(1) if match else None


def _parse_video_response(body: str) -> str | None:
    """GetVideoUrl returns a JSON string with the tokenized HLS playlist URL."""
    if not body:
        return None
    try:
        data: Any = json.loads(body)
    except ValueError:
        _LOGGER.debug("Unexpected GetVideoUrl body: %.200s", body)
        return None
    if isinstance(data, str) and data.startswith("http"):
        return data
    if isinstance(data, dict):
        for key in ("url", "Url", "videoUrl", "VideoUrl"):
            if isinstance(data.get(key), str):
                return data[key]
    _LOGGER.debug("Unrecognised GetVideoUrl response: %.200s", body)
    return None


class Ga511Client:
    """Fetches stream URLs and snapshots for 511GA cameras."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._verification_token: str | None = None
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)

    async def _async_refresh_verification_token(self) -> None:
        """Load the map page like a browser would, picking up the anti-forgery token + cookie."""
        async with self._session.get(
            f"{BASE_URL}/map", headers=_BASE_HEADERS, timeout=self._timeout
        ) as resp:
            resp.raise_for_status()
            html = await resp.text()
        for pattern in _TOKEN_PATTERNS:
            if match := pattern.search(html):
                self._verification_token = match.group(1)
                return
        _LOGGER.debug("No __RequestVerificationToken found on the 511GA map page")

    async def async_get_video_url(self, image_id: str) -> str | None:
        """Return a fresh tokenized HLS URL, or None if the camera has no video."""
        for attempt in range(2):
            headers = dict(_XHR_HEADERS)
            if self._verification_token:
                headers["__RequestVerificationToken"] = self._verification_token
            params = {"imageId": image_id, "_": str(int(time.time() * 1000))}
            async with self._session.get(
                f"{BASE_URL}/Camera/GetVideoUrl",
                params=params,
                headers=headers,
                timeout=self._timeout,
            ) as resp:
                resp.raise_for_status()
                body = (await resp.text()).strip()
            if url := _parse_video_response(body):
                return url
            if attempt == 0:
                # An empty answer usually means the request didn't look like the map page's.
                await self._async_refresh_verification_token()
        return None

    async def async_fetch(self, url: str) -> tuple[bytes, str]:
        """GET an upstream HLS resource (playlist or segment) the way the map's player does."""
        async with self._session.get(
            url, headers=_STREAM_HEADERS, timeout=self._timeout
        ) as resp:
            resp.raise_for_status()
            return await resp.read(), resp.headers.get("Content-Type", "")

    async def async_get_snapshot(self, image_id: str) -> bytes:
        """Return the current still image (JPEG) for the camera."""
        async with self._session.get(
            f"{BASE_URL}/map/Cctv/{image_id}",
            params={"t": str(int(time.time()))},
            headers=_BASE_HEADERS,
            timeout=self._timeout,
        ) as resp:
            resp.raise_for_status()
            content_type = resp.headers.get("Content-Type", "")
            data = await resp.read()
        if not content_type.startswith("image/") or not data:
            raise Ga511Error(f"camera {image_id} did not return an image ({content_type})")
        return data
