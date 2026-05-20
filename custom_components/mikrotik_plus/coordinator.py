from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN
from .routeros import MikroTikRestClient, MikroTikRestError
from .switchos import MikroTikSwitchOSClient, MikroTikSwitchOSError

_LOGGER = logging.getLogger(__name__)


class MikroTikCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, client: MikroTikRestClient | MikroTikSwitchOSClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client

    async def _async_update_data(self) -> dict:
        try:
            return await self.client.snapshot()
        except (MikroTikRestError, MikroTikSwitchOSError) as err:
            raise UpdateFailed(str(err)) from err
