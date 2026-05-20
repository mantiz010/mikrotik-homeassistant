from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MikroTikCoordinator
from .entity import MikroTikEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MikroTikCoordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data or {}
    entities: list[BinarySensorEntity] = [
        MikroTikOnlineSensor(coordinator, entry.entry_id),
    ]
    if data.get("device_type") != "switchos":
        entities.append(MikroTikDefaultRouteSensor(coordinator, entry.entry_id))
    for item in data.get("interfaces", []):
        name = item.get("name")
        if name:
            entities.append(MikroTikInterfaceRunningSensor(coordinator, entry.entry_id, name))
    async_add_entities(entities)


class MikroTikOnlineSensor(MikroTikEntity, BinarySensorEntity):
    _attr_name = "Device Online"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: MikroTikCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "router_online")

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success


class MikroTikDefaultRouteSensor(MikroTikEntity, BinarySensorEntity):
    _attr_name = "Default Route Active"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: MikroTikCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "default_route_active")

    @property
    def is_on(self) -> bool:
        for route in self.coordinator.data.get("routes", []):
            if route.get("dst-address") == "0.0.0.0/0" and route.get("active") in (True, "true"):
                return True
        return False


class MikroTikInterfaceRunningSensor(MikroTikEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: MikroTikCoordinator, entry_id: str, interface: str) -> None:
        super().__init__(coordinator, entry_id, f"interface_{interface}_running")
        self._interface = interface
        self._attr_name = f"{interface} Running"

    @property
    def is_on(self) -> bool:
        for item in self.coordinator.data.get("interfaces", []):
            if item.get("name") == self._interface:
                return item.get("running") in (True, "true")
        return False
