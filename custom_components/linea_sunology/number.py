"""Nombre SoC minimum : simulation ou reflet non modifiable en lecture seule."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import READ_ONLY_ERROR, STOREY_MIN_SOC_MAX, STOREY_MIN_SOC_MIN
from .core import InvalidSimulationCommand
from .entity import LineaSunologyEntity
from .runtime import LineaSunologyRuntimeData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Ajoute le nombre de SoC minimum."""
    runtime: LineaSunologyRuntimeData = entry.runtime_data
    async_add_entities([StoreyMinSocNumber(runtime.coordinator, entry)])


class StoreyMinSocNumber(LineaSunologyEntity, NumberEntity):
    """SoC minimum simulé ou reflet du SoC minimum réel, borné à 5–100 %."""

    _attr_native_min_value = STOREY_MIN_SOC_MIN
    _attr_native_max_value = STOREY_MIN_SOC_MAX
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = self.mode_name("SoC minimum")
        self._attr_unique_id = f"{entry.entry_id}_storey_min_soc"

    @property
    def native_value(self) -> float | None:
        """Retourne le SoC minimum simulé ou réel."""
        value = self.coordinator.data.battery.min_soc
        return None if value is None else float(value)

    async def async_set_native_value(self, value: float) -> None:
        """Modifie l'état local en simulation ; refuse toute écriture en réel."""
        if self.coordinator.backend.read_only:
            raise ServiceValidationError(READ_ONLY_ERROR)
        try:
            await self.hass.async_add_executor_job(
                self.coordinator.backend.set_min_soc,
                int(value),
            )
        except InvalidSimulationCommand as err:
            raise ServiceValidationError(str(err)) from err
        await self.coordinator.async_request_refresh()
