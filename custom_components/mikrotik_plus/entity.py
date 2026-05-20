from __future__ import annotations

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MikroTikCoordinator


class MikroTikEntity(CoordinatorEntity[MikroTikCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MikroTikCoordinator, entry_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._entry_id = entry_id
        self._key = key
        data = coordinator.data or {}
        identity = data.get("identity", {})
        resource = data.get("resource", {})
        self._router_name = identity.get("name") or "MikroTik"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry_id)},
            "name": self._router_name,
            "manufacturer": "MikroTik",
            "model": resource.get("board-name") or data.get("device_type", "MikroTik"),
        }

    @property
    def unique_id(self) -> str:
        return f"{self._entry_id}_{self._key}"
