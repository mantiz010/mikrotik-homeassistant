from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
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
    DEVICE_TYPE_ROUTEROS,
    DEVICE_TYPE_SWITCHOS,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import MikroTikCoordinator
from .routeros import MikroTikConfig, MikroTikRestClient
from .switchos import MikroTikSwitchOSClient, SwitchOSConfig


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    device_type = entry.data.get(CONF_DEVICE_TYPE, DEVICE_TYPE_ROUTEROS)
    if device_type == DEVICE_TYPE_SWITCHOS:
        client = MikroTikSwitchOSClient(
            SwitchOSConfig(
                host=entry.data[CONF_HOST],
                username=entry.data[CONF_USERNAME],
                password=entry.data[CONF_PASSWORD],
                port=entry.data.get(CONF_PORT, DEFAULT_PORT),
            )
        )
    else:
        cfg = MikroTikConfig(
            host=entry.data[CONF_HOST],
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
            port=entry.data.get(CONF_PORT, DEFAULT_PORT),
            use_ssl=entry.data.get(CONF_USE_SSL, False),
            verify_ssl=entry.data.get(CONF_VERIFY_SSL, False),
        )
        client = MikroTikRestClient(async_get_clientsession(hass), cfg)
    coordinator = MikroTikCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded
