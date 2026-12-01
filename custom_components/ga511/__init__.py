"""511GA Traffic Cameras: Georgia DOT traffic cameras as Home Assistant cameras."""

from __future__ import annotations

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import Ga511Client
from .const import CONF_IMAGE_ID
from .proxy import CameraRelay, async_setup_relay_view

PLATFORMS = [Platform.CAMERA]

type Ga511ConfigEntry = ConfigEntry[Ga511Client]


async def async_setup_entry(hass: HomeAssistant, entry: Ga511ConfigEntry) -> bool:
    """Set up one 511GA camera."""
    # Each entry gets its own session (with a cookie jar for the 511ga.org anti-forgery
    # cookie). HA closes it automatically when this entry unloads, so it must never be
    # shared with other entries — a shared one dies when the entry that created it is removed.
    client = Ga511Client(async_create_clientsession(hass, cookie_jar=aiohttp.CookieJar()))
    entry.runtime_data = client
    relays = async_setup_relay_view(hass)["relays"]
    relays[entry.data[CONF_IMAGE_ID]] = CameraRelay(client, entry.data[CONF_IMAGE_ID])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Ga511ConfigEntry) -> bool:
    """Unload a 511GA camera."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        async_setup_relay_view(hass)["relays"].pop(entry.data[CONF_IMAGE_ID], None)
    return unloaded
