"""Sélecteur mode de travail : simulation ou reflet non modifiable en lecture seule."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import READ_ONLY_ERROR, STOREY_WORKING_MODES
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
    """Mode de travail simulé ou reflet du mode réel, non modifiable en réel."""

    _attr_options = list(STOREY_WORKING_MODES)

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = self.mode_name("Mode de travail")
        self._attr_unique_id = f"{entry.entry_id}_storey_working_mode"

    @property
    def current_option(self) -> str | None:
        """Retourne le mode simulé ou réel courant."""
        return self.coordinator.data.battery.working_mode

    async def async_select_option(self, option: str) -> None:
        """Modifie l'état local en simulation ; refuse toute écriture en réel."""
        if self.coordinator.backend.read_only:
            raise ServiceValidationError(READ_ONLY_ERROR)
        try:
            await self.hass.async_add_executor_job(
                self.coordinator.backend.set_working_mode,
                option,
            )
        except InvalidSimulationCommand as err:
            raise ServiceValidationError(str(err)) from err
        await self.coordinator.async_request_refresh()
