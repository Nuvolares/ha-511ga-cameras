"""Camera entity for a 511GA traffic camera."""

from __future__ import annotations

import logging

import aiohttp

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import Ga511ConfigEntry
from .api import Ga511Client, Ga511Error
from .const import BASE_URL, CONF_IMAGE_ID, DOMAIN
from .proxy import relay_url

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Ga511ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the camera for this config entry."""
    async_add_entities([Ga511Camera(entry.runtime_data, entry)])


class Ga511Camera(Camera):
    """A 511GA camera: still image from the map, live HLS via the local token relay."""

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

    async def stream_source(self) -> str:
        """Permanent local relay URL; the relay renews 511GA's 120 s tokens itself."""
        return relay_url(self.hass, self._image_id)

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the latest still image, falling back to the last good one."""
        try:
            self._last_image = await self._client.async_get_snapshot(self._image_id)
        except (aiohttp.ClientError, TimeoutError, Ga511Error) as err:
            _LOGGER.debug("Snapshot failed for 511GA camera %s: %s", self._image_id, err)
        return self._last_image
