"""Local HLS relay that hides 511GA's short-lived stream tokens.

511GA stream URLs carry a token that expires after ~120 s. go2rtc / the stream
component only read the source URL once, so a long-running stream died when its
token expired. Instead we hand them a permanent local URL:

    <ha>/api/ga511/<secret>/<image_id>/index.m3u8

and on every playlist request we serve the *current* upstream media playlist,
fetched with a token we renew every 60 s (like the 511ga.org player). Segment URIs
are rewritten to `seg/<sequence>.ts`; the media sequence numbers are the same
across upstream sessions, so a token change is invisible to the player.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
import hmac
import logging
import re
import secrets
import time
from urllib.parse import urljoin

import aiohttp
from aiohttp import web

from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import HomeAssistant

from .api import Ga511Client, Ga511Error
from .const import DOMAIN, RENEW_RETRY_SECONDS, TOKEN_REFRESH_SECONDS, TOKEN_USABLE_SECONDS

_LOGGER = logging.getLogger(__name__)

_SEQ_PATTERN = re.compile(r"_(\d+)\.ts(?:\?|$)")
_MAX_SEGMENTS = 30
_NO_CACHE = {"Cache-Control": "no-cache"}


class CameraRelay:
    """Serves one camera's live HLS with transparently renewed tokens."""

    def __init__(self, client: Ga511Client, image_id: str) -> None:
        self._client = client
        self._image_id = image_id
        self._lock = asyncio.Lock()
        self._chunklist_url: str | None = None
        self._renew_at = 0.0
        self._expires_at = 0.0
        self._segments: OrderedDict[str, str] = OrderedDict()

    def _invalidate(self) -> None:
        self._chunklist_url = None

    async def _async_chunklist_url(self) -> str:
        """Upstream media-playlist URL with a valid token, renewed every 60 s.

        A token lives 120 s, so a failed renewal is not fatal: keep serving the
        current URL until it is close to expiring and retry the renewal shortly.
        """
        async with self._lock:
            now = time.monotonic()
            if self._chunklist_url and now < self._renew_at:
                return self._chunklist_url
            try:
                return await self._async_renew()
            except (aiohttp.ClientError, TimeoutError, Ga511Error) as err:
                if self._chunklist_url and now < self._expires_at:
                    _LOGGER.debug(
                        "Token renewal for 511GA camera %s failed (%s); reusing current token",
                        self._image_id,
                        err,
                    )
                    self._renew_at = now + RENEW_RETRY_SECONDS
                    return self._chunklist_url
                raise

    async def _async_renew(self) -> str:
        """Fetch a fresh tokenized master playlist and resolve its media playlist."""
        master_url = await self._client.async_get_video_url(self._image_id)
        if not master_url:
            raise Ga511Error(f"no video URL for camera {self._image_id}")
        body, _ = await self._client.async_fetch(master_url)
        text = body.decode("utf-8", "replace")
        if "#EXTINF" in text:
            chunklist = master_url  # already a media playlist
        else:
            line = next(
                (ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")),
                None,
            )
            if line is None:
                raise Ga511Error(f"empty master playlist for camera {self._image_id}")
            chunklist = urljoin(master_url, line)
        now = time.monotonic()
        self._chunklist_url = chunklist
        self._renew_at = now + TOKEN_REFRESH_SECONDS
        self._expires_at = now + TOKEN_USABLE_SECONDS
        _LOGGER.debug("Renewed stream token for 511GA camera %s", self._image_id)
        return chunklist

    async def async_playlist(self) -> str:
        """The current media playlist with segment URIs pointing at this relay."""
        for attempt in range(2):
            url = await self._async_chunklist_url()
            try:
                body, _ = await self._client.async_fetch(url)
                break
            except (aiohttp.ClientError, TimeoutError) as err:
                if attempt:
                    raise
                if isinstance(err, aiohttp.ClientResponseError) and err.status in (401, 403, 404, 410):
                    self._invalidate()  # token/session rejected: renew, then retry
                # otherwise a transient network/server hiccup: just retry once
        out: list[str] = []
        for line in body.decode("utf-8", "replace").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                upstream = urljoin(url, stripped)
                match = _SEQ_PATTERN.search(stripped)
                name = f"{match.group(1)}.ts" if match else f"{abs(hash(stripped.split('?')[0]))}.ts"
                self._segments[name] = upstream
                self._segments.move_to_end(name)
                out.append(f"seg/{name}")
            else:
                out.append(line)
        while len(self._segments) > _MAX_SEGMENTS:
            self._segments.popitem(last=False)
        return "\n".join(out) + "\n"

    async def async_segment(self, name: str) -> bytes:
        """Fetch a segment listed in a recent playlist."""
        url = self._segments.get(name)
        if url is None:
            raise KeyError(name)
        try:
            body, _ = await self._client.async_fetch(url)
        except (aiohttp.ClientError, TimeoutError) as err:
            if isinstance(err, aiohttp.ClientResponseError) and err.status in (401, 403, 404, 410):
                # Token expired between playlist and segment: refresh the listing first.
                self._invalidate()
                await self.async_playlist()
            # Retry once (also covers transient network/server hiccups).
            body, _ = await self._client.async_fetch(self._segments.get(name, url))
        return body


def async_setup_relay_view(hass: HomeAssistant) -> dict:
    """Register the relay endpoint once and return the shared relay registry."""
    data = hass.data.get(DOMAIN)
    if data is None:
        data = hass.data[DOMAIN] = {"secret": secrets.token_urlsafe(24), "relays": {}}
        hass.http.register_view(Ga511RelayView())
    return data


def relay_url(hass: HomeAssistant, image_id: str) -> str:
    """Permanent local URL of a camera's relayed HLS stream.

    Consumers (go2rtc, the stream worker) run on the HA host itself, so loopback is used.
    """
    api = hass.config.api
    scheme = "https" if api and api.use_ssl else "http"
    port = api.port if api else 8123
    secret = hass.data[DOMAIN]["secret"]
    return f"{scheme}://127.0.0.1:{port}/api/ga511/{secret}/{image_id}/index.m3u8"


class Ga511RelayView(HomeAssistantView):
    """Unauthenticated (secret-in-path) HLS endpoint for go2rtc / the stream worker."""

    url = "/api/ga511/{secret}/{image_id}/{path:.+}"
    name = "api:ga511:relay"
    requires_auth = False

    async def get(
        self, request: web.Request, secret: str, image_id: str, path: str
    ) -> web.StreamResponse:
        """Serve the playlist or a segment."""
        data = request.app[KEY_HASS].data.get(DOMAIN)
        if not data or not hmac.compare_digest(secret, data["secret"]):
            return web.Response(status=404)
        relay: CameraRelay | None = data["relays"].get(image_id)
        if relay is None:
            return web.Response(status=404)
        try:
            if path == "index.m3u8":
                return web.Response(
                    text=await relay.async_playlist(),
                    content_type="application/vnd.apple.mpegurl",
                    headers=_NO_CACHE,
                )
            if path.startswith("seg/"):
                return web.Response(
                    body=await relay.async_segment(path[4:]),
                    content_type="video/mp2t",
                    headers=_NO_CACHE,
                )
        except KeyError:
            return web.Response(status=404)
        except (aiohttp.ClientError, TimeoutError, Ga511Error) as err:
            _LOGGER.warning("511GA relay error for camera %s: %s", image_id, err)
            return web.Response(status=502)
        return web.Response(status=404)
