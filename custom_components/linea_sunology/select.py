"""Sélecteur de simulation : mode de travail Storey."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STOREY_WORKING_MODES
from .core import InvalidSimulationCommand
from .entity import LineaSunologyEntity
from .runtime import LineaSunologyRuntimeData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Ajoute le sélecteur de mode de travail."""
    runtime: LineaSunologyRuntimeData = entry.runtime_data
    async_add_entities([StoreyWorkingModeSelect(runtime.coordinator, entry)])


class StoreyWorkingModeSelect(LineaSunologyEntity, SelectEntity):
    """Mode de travail simulé, limité aux valeurs officielles connues."""

    _attr_name = "Mode de travail (simulation)"
    _attr_options = list(STOREY_WORKING_MODES)

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_storey_working_mode"

    @property
    def current_option(self) -> str:
        """Retourne le mode simulé courant."""
        return self.coordinator.data.battery.working_mode

    async def async_select_option(self, option: str) -> None:
        """Modifie uniquement l'état local de simulation."""
        try:
            await self.hass.async_add_executor_job(
                self.coordinator.backend.set_working_mode,
                option,
            )
        except InvalidSimulationCommand as err:
            raise ServiceValidationError(str(err)) from err
        await self.coordinator.async_request_refresh()
