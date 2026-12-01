"""Config flow: add one 511GA camera per entry."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Ga511Client, Ga511Error, parse_camera_id
from .const import BASE_URL, CONF_CAMERA, CONF_IMAGE_ID, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_CAMERA): str,
        vol.Optional(CONF_NAME): str,
    }
)


class Ga511ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding a 511GA camera."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the camera id (or its image URL) and an optional name."""
        errors: dict[str, str] = {}
        if user_input is not None:
            image_id = parse_camera_id(user_input[CONF_CAMERA])
            if image_id is None:
                errors[CONF_CAMERA] = "invalid_camera"
            else:
                await self.async_set_unique_id(image_id)
                self._abort_if_unique_id_configured()
                client = Ga511Client(async_get_clientsession(self.hass))
                try:
                    await client.async_get_snapshot(image_id)
                except (aiohttp.ClientError, TimeoutError):
                    errors["base"] = "cannot_connect"
                except Ga511Error:
                    errors[CONF_CAMERA] = "camera_not_found"
                else:
                    title = (user_input.get(CONF_NAME) or "").strip() or f"511GA camera {image_id}"
                    return self.async_create_entry(title=title, data={CONF_IMAGE_ID: image_id})

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(STEP_USER_SCHEMA, user_input),
            errors=errors,
            description_placeholders={
                "example_url": f"{BASE_URL}/map/Cctv/22980",
                "example_id": "22980",
            },
        )
