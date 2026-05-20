from __future__ import annotations

from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfDataRate, UnitOfInformation, UnitOfTemperature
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
    is_switchos = data.get("device_type") == "switchos"
    entities: list[SensorEntity] = [
        MikroTikValueSensor(coordinator, entry.entry_id, "uptime", "Uptime", _resource("uptime")),
        MikroTikValueSensor(
            coordinator,
            entry.entry_id,
            "version",
            "SwitchOS Version" if is_switchos else "RouterOS Version",
            _resource("version"),
        ),
        MikroTikValueSensor(coordinator, entry.entry_id, "interface_count", "Interface Count", _interface_count),
    ]
    if is_switchos:
        entities.append(
            MikroTikValueSensor(
                coordinator,
                entry.entry_id,
                "temperature",
                "Temperature",
                _resource("temperature"),
                UnitOfTemperature.CELSIUS,
                SensorDeviceClass.TEMPERATURE,
            )
        )
    else:
        entities.extend(
            [
                MikroTikValueSensor(coordinator, entry.entry_id, "cpu_load", "CPU Load", _cpu_load, PERCENTAGE),
                MikroTikValueSensor(
                    coordinator,
                    entry.entry_id,
                    "free_memory",
                    "Free Memory",
                    _resource_int("free-memory"),
                    UnitOfInformation.BYTES,
                    SensorDeviceClass.DATA_SIZE,
                ),
                MikroTikValueSensor(
                    coordinator,
                    entry.entry_id,
                    "total_memory",
                    "Total Memory",
                    _resource_int("total-memory"),
                    UnitOfInformation.BYTES,
                    SensorDeviceClass.DATA_SIZE,
                ),
                MikroTikValueSensor(
                    coordinator,
                    entry.entry_id,
                    "active_dhcp_leases",
                    "Active DHCP Leases",
                    _active_dhcp_leases,
                ),
            ]
        )

    for item in data.get("interfaces", []):
        name = item.get("name")
        if not name:
            continue
        entities.extend(
            [
                MikroTikInterfaceRateSensor(coordinator, entry.entry_id, name, "rx"),
                MikroTikInterfaceRateSensor(coordinator, entry.entry_id, name, "tx"),
            ]
        )
    async_add_entities(entities)


class MikroTikValueSensor(MikroTikEntity, SensorEntity):
    def __init__(
        self,
        coordinator: MikroTikCoordinator,
        entry_id: str,
        key: str,
        name: str,
        value_fn: Callable[[dict], Any],
        unit: str | None = None,
        device_class: SensorDeviceClass | None = None,
    ) -> None:
        super().__init__(coordinator, entry_id, key)
        self._attr_name = name
        self._value_fn = value_fn
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class

    @property
    def native_value(self) -> Any:
        return self._value_fn(self.coordinator.data or {})


class MikroTikInterfaceRateSensor(MikroTikEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATA_RATE
    _attr_native_unit_of_measurement = UnitOfDataRate.BYTES_PER_SECOND
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MikroTikCoordinator, entry_id: str, interface: str, direction: str) -> None:
        super().__init__(coordinator, entry_id, f"interface_{interface}_{direction}")
        self._interface = interface
        self._direction = direction
        self._attr_name = f"{interface} {direction.upper()} Rate"

    @property
    def native_value(self) -> int | None:
        for item in self.coordinator.data.get("interfaces", []):
            if item.get("name") == self._interface:
                return _to_int(item.get(f"{self._direction}-byte", item.get(f"{self._direction}-bytes-per-second")))
        return None


def _resource(key: str) -> Callable[[dict], Any]:
    return lambda data: data.get("resource", {}).get(key)


def _resource_int(key: str) -> Callable[[dict], int | None]:
    return lambda data: _to_int(data.get("resource", {}).get(key))


def _cpu_load(data: dict) -> int | None:
    return _to_int(data.get("resource", {}).get("cpu-load"))


def _active_dhcp_leases(data: dict) -> int:
    return sum(1 for lease in data.get("dhcp_leases", []) if lease.get("status") == "bound" or lease.get("active-address"))


def _interface_count(data: dict) -> int:
    return len(data.get("interfaces", []))


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value).replace(" ", ""))
    except (TypeError, ValueError):
        return None
