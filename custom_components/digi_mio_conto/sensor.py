from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_ACTIVATION_DATE,
    ATTR_EXPIRATION_DATE,
    ATTR_INITIAL_VALUE,
    ATTR_LAST_RECHARGE_DATE,
    ATTR_OPTION_NAME,
    ATTR_PHONE_NUMBER,
    ATTR_ROLLOVER,
    ATTR_UNLIMITED,
    DOMAIN,
)
from .coordinator import DigiMioContoCoordinator


@dataclass(frozen=True)
class SensorSpec:
    key: str
    name: str
    icon: str
    getter: Callable[[dict[str, Any]], Any]
    unit: str | None = None
    device_class: SensorDeviceClass | None = None


def _credit(data: dict[str, Any]) -> str | None:
    return data.get("resultsCredit", {}).get("value")


def _internet(data: dict[str, Any]) -> str | None:
    items = data.get("balancesInternet", [])
    return items[0].get("value") if items else None


def _number(value: Any) -> float | None:
    if value is None:
        return None
    match = re.search(r"-?\d+(?:[.,]\d+)?", str(value))
    return float(match.group(0).replace(",", ".")) if match else None


def _internet_total(data: dict[str, Any]) -> float | None:
    items = data.get("balancesInternet", [])
    return _number(items[0].get("initialValue")) if items else None


def _internet_used(data: dict[str, Any]) -> float | None:
    items = data.get("balancesInternet", [])
    if not items:
        return None
    total = _number(items[0].get("initialValue"))
    remaining = _number(items[0].get("value"))
    if total is None or remaining is None:
        return None
    return round(max(total - remaining, 0), 2)


def _voice(name: str, data: dict[str, Any]) -> str | None:
    for item in data.get("balancesVoice", []):
        if item.get("name") == name:
            return "illimitato" if item.get("is_unlimited") else item.get("value")
    return None


def _option(data: dict[str, Any]) -> str | None:
    items = data.get("extraOptions", [])
    return items[0].get("name") if items else None


SENSORS = (
    SensorSpec("credit", "Credito", "mdi:cash", _credit, "EUR", SensorDeviceClass.MONETARY),
    SensorSpec("internet", "Giga residui", "mdi:database", _internet, "GB"),
    SensorSpec("internet_used", "Giga consumati", "mdi:chart-donut", _internet_used, "GB"),
    SensorSpec("internet_total", "Giga totali piano", "mdi:database-check", _internet_total, "GB"),
    # The provider can return "illimitato", so these sensors must remain text-capable.
    SensorSpec("minutes_offnet", "Minuti verso tutti", "mdi:phone", lambda d: _voice("OFF-NET", d)),
    SensorSpec("minutes_onnet", "Minuti verso DIGI", "mdi:phone-in-talk", lambda d: _voice("ON-NET", d)),
    SensorSpec("minutes_italy", "Minuti verso Italia", "mdi:phone-in-talk", lambda d: _voice("ON-NET-AND-IT", d)),
    SensorSpec("phone_number", "Numero di telefono", "mdi:sim", lambda d: d.get("phone_number")),
    SensorSpec("active_option", "Opzione attiva", "mdi:sim-outline", _option),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DigiMioContoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(DigiSensor(coordinator, entry, spec) for spec in SENSORS)


class DigiSensor(CoordinatorEntity[DigiMioContoCoordinator], SensorEntity):
    def __init__(self, coordinator: DigiMioContoCoordinator, entry: ConfigEntry, spec: SensorSpec) -> None:
        super().__init__(coordinator)
        self._spec = spec
        self._attr_unique_id = f"{entry.entry_id}_{spec.key}"
        self._attr_name = spec.name
        self._attr_icon = spec.icon
        self._attr_native_unit_of_measurement = spec.unit
        self._attr_device_class = spec.device_class
        self._attr_has_entity_name = True
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": "Digi Mio Conto",
            "manufacturer": "DIGI Mobil",
            "model": "Mio Conto",
        }

    @property
    def native_value(self) -> Any:
        return self._spec.getter(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        option = (data.get("extraOptions") or [{}])[0]
        internet = (data.get("balancesInternet") or [{}])[0]
        if self._spec.key == "active_option":
            return {
                ATTR_ACTIVATION_DATE: option.get("activation_date"),
                ATTR_EXPIRATION_DATE: option.get("expiration_date"),
            }
        if self._spec.key == "internet":
            return {
                ATTR_INITIAL_VALUE: internet.get("initialValue"),
                ATTR_ACTIVATION_DATE: internet.get("activation_date"),
                ATTR_EXPIRATION_DATE: internet.get("expiration_date"),
                ATTR_ROLLOVER: internet.get("rollover"),
                ATTR_UNLIMITED: internet.get("is_unlimited"),
            }
        if self._spec.key == "credit":
            return {ATTR_LAST_RECHARGE_DATE: data.get("resultsCredit", {}).get("last_recharge_date")}
        return None
