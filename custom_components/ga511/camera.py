"""Camera entity for a 511GA traffic camera."""

from __future__ import annotations

from datetime import datetime
import logging

import aiohttp

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from . import Ga511ConfigEntry
from .api import Ga511Client, Ga511Error
from .const import BASE_URL, CONF_IMAGE_ID, DOMAIN, STREAM_REFRESH_INTERVAL

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Ga511ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the camera for this config entry."""
    async_add_entities([Ga511Camera(entry.runtime_data, entry)])


class Ga511Camera(Camera):
    """A 511GA camera: still image from the map, live HLS with auto-refreshed tokens."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = CameraEntityFeature.STREAM

    def __init__(self, client: Ga511Client, entry: Ga511ConfigEntry) -> None:
        super().__init__()
        self._client = client
        self._image_id: str = entry.data[CONF_IMAGE_ID]
        self._last_image: bytes | None = None
        self._attr_unique_id = self._image_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._image_id)},
            name=entry.title,
            manufacturer="Georgia DOT (511GA)",
            model="Traffic camera",
            configuration_url=f"{BASE_URL}/map",
        )
        self._attr_extra_state_attributes = {"image_id": self._image_id}

    async def async_added_to_hass(self) -> None:
        """Start refreshing the stream token while the entity exists."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._async_refresh_stream, STREAM_REFRESH_INTERVAL
            )
        )

    async def _async_refresh_stream(self, _now: datetime) -> None:
        """Keep a freshly tokenized URL ready for the stream's next (re)start.

        The token only gates *opening* a stream; forcing a restart with
        `stream.update_source()` every 90 s made playback stutter. So just swap the
        source in place: a running stream keeps playing, and whenever it restarts
        (error, idle timeout, reopened) it picks up a still-valid URL.
        """
        if self.stream is None:
            return
        if url := await self.stream_source():
            self.stream.source = url
            _LOGGER.debug("Refreshed stream URL for 511GA camera %s", self._image_id)

    async def stream_source(self) -> str | None:
        """Return a fresh tokenized HLS URL (tokens are only valid ~120 s)."""
        try:
            return await self._client.async_get_video_url(self._image_id)
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.warning("Could not get a stream URL for 511GA camera %s: %s", self._image_id, err)
            return None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the latest still image, falling back to the last good one."""
        try:
            self._last_image = await self._client.async_get_snapshot(self._image_id)
        except (aiohttp.ClientError, TimeoutError, Ga511Error) as err:
            _LOGGER.debug("Snapshot failed for 511GA camera %s: %s", self._image_id, err)
        return self._last_image
