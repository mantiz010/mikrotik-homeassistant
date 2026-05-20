from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_DEVICE_TYPE,
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
    CONF_USE_SSL,
    CONF_VERIFY_SSL,
    DEFAULT_PORT,
    DEVICE_TYPE_AUTO,
    DEVICE_TYPE_ROUTEROS,
    DEVICE_TYPE_SWITCHOS,
    DOMAIN,
)
from .routeros import MikroTikConfig, MikroTikRestClient, MikroTikRestError
from .switchos import MikroTikSwitchOSClient, MikroTikSwitchOSError, SwitchOSConfig


class MikroTikPlusConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}

        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_HOST])
            self._abort_if_unique_id_configured()

            try:
                data, device_type = await _probe_device(self.hass, user_input)
            except (MikroTikRestError, MikroTikSwitchOSError):
                errors["base"] = "cannot_connect"
            else:
                title = data.get("identity", {}).get("name") or user_input[CONF_HOST]
                user_input = dict(user_input)
                user_input[CONF_DEVICE_TYPE] = device_type
                return self.async_create_entry(title=title, data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_USERNAME, default="homeassistant"): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
                vol.Optional(CONF_DEVICE_TYPE, default=DEVICE_TYPE_AUTO): vol.In(
                    [DEVICE_TYPE_AUTO, DEVICE_TYPE_ROUTEROS, DEVICE_TYPE_SWITCHOS]
                ),
                vol.Optional(CONF_USE_SSL, default=False): bool,
                vol.Optional(CONF_VERIFY_SSL, default=False): bool,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


async def _probe_device(hass, user_input: dict[str, Any]) -> tuple[dict[str, Any], str]:
    wanted = user_input.get(CONF_DEVICE_TYPE, DEVICE_TYPE_AUTO)
    if wanted in (DEVICE_TYPE_AUTO, DEVICE_TYPE_ROUTEROS):
        cfg = MikroTikConfig(
            host=user_input[CONF_HOST],
            username=user_input[CONF_USERNAME],
            password=user_input[CONF_PASSWORD],
            port=user_input[CONF_PORT],
            use_ssl=user_input[CONF_USE_SSL],
            verify_ssl=user_input[CONF_VERIFY_SSL],
        )
        client = MikroTikRestClient(async_get_clientsession(hass), cfg)
        try:
            return await client.snapshot(), DEVICE_TYPE_ROUTEROS
        except MikroTikRestError:
            if wanted == DEVICE_TYPE_ROUTEROS:
                raise

    cfg = SwitchOSConfig(
        host=user_input[CONF_HOST],
        username=user_input[CONF_USERNAME],
        password=user_input[CONF_PASSWORD],
        port=user_input[CONF_PORT],
    )
    client = MikroTikSwitchOSClient(cfg)
    return await client.snapshot(), DEVICE_TYPE_SWITCHOS
