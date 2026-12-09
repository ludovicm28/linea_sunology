"""Capteurs de simulation ou de lecture seule LINEA Sunology."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .core import LineaSnapshot
from .entity import LineaSunologyEntity
from .runtime import LineaSunologyRuntimeData


@dataclass(frozen=True, kw_only=True)
class LineaSensorDescription(SensorEntityDescription):
    """Description d'un capteur avec sa fonction de lecture."""

    value_fn: Callable[[LineaSnapshot], float | int | str | None]


SENSORS: tuple[LineaSensorDescription, ...] = (
    LineaSensorDescription(
        key="battery_soc",
        name="SoC batterie",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.battery.soc,
    ),
    LineaSensorDescription(
        key="battery_status",
        name="Statut batterie",
        icon="mdi:battery-heart-variant",
        value_fn=lambda data: data.battery.status,
    ),
    LineaSensorDescription(
        key="stream_pv_power",
        name="Puissance PV STREAM",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.stream.pv_power_w,
    ),
    LineaSensorDescription(
        key="stream_grid_power",
        name="Puissance réseau STREAM",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.stream.grid_power_w,
    ),
    LineaSensorDescription(
        key="stream_import_energy",
        name="Énergie importée STREAM",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.stream.import_energy_kwh,
    ),
    LineaSensorDescription(
        key="stream_export_energy",
        name="Énergie exportée STREAM",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.stream.export_energy_kwh,
    ),
    LineaSensorDescription(
        key="simulation",
        name="Mode de fonctionnement",
        icon="mdi:test-tube",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: "simulation" if data.simulation else "lecture seule",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Ajoute les capteurs de l'entrée."""
    runtime: LineaSunologyRuntimeData = entry.runtime_data
    async_add_entities(
        LineaSunologySensor(runtime.coordinator, entry, description)
        for description in SENSORS
    )


class LineaSunologySensor(LineaSunologyEntity, SensorEntity):
    """Capteur en lecture seule alimenté par la simulation ou les états Sunology."""

    def __init__(
        self,
        coordinator,
        entry: ConfigEntry,
        description: LineaSensorDescription,
    ) -> None:
        super().__init__(coordinator, entry)
        self._description = description
        self.entity_description = description
        self._attr_name = self.mode_name(description.name)
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

    @property
    def available(self) -> bool:
        """Un capteur sans valeur exploitable est indisponible."""
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> float | int | str | None:
        """Retourne la valeur simulée ou lue en lecture seule."""
        return self._description.value_fn(self.coordinator.data)
