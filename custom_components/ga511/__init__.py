"""511GA Traffic Cameras: Georgia DOT traffic cameras as Home Assistant cameras."""

from __future__ import annotations

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import Ga511Client
from .const import DOMAIN

PLATFORMS = [Platform.CAMERA]

type Ga511ConfigEntry = ConfigEntry[Ga511Client]


async def async_setup_entry(hass: HomeAssistant, entry: Ga511ConfigEntry) -> bool:
    """Set up one 511GA camera."""
    if DOMAIN not in hass.data:
        # One shared session with its own cookie jar for the 511ga.org anti-forgery cookie.
        hass.data[DOMAIN] = Ga511Client(
            async_create_clientsession(hass, cookie_jar=aiohttp.CookieJar())
        )
    entry.runtime_data = hass.data[DOMAIN]
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Ga511ConfigEntry) -> bool:
    """Unload a 511GA camera."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
