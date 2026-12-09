"""Bouton redémarrage STOREY : simulation uniquement."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import READ_ONLY_ERROR
from .entity import LineaSunologyEntity
from .runtime import LineaSunologyRuntimeData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Ajoute le bouton de redémarrage simulé."""
    runtime: LineaSunologyRuntimeData = entry.runtime_data
    async_add_entities([StoreyRebootButton(runtime.coordinator, entry)])


class StoreyRebootButton(LineaSunologyEntity, ButtonEntity):
    """Redémarrage simulé ; indisponible et refusé en lecture seule."""

    _attr_icon = "mdi:restart"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = self.mode_name("Redémarrer STOREY")
        self._attr_unique_id = f"{entry.entry_id}_storey_reboot"

    @property
    def available(self) -> bool:
        """Le bouton n'est jamais actionnable en lecture seule."""
        return super().available and not self.coordinator.backend.read_only

    async def async_press(self) -> None:
        """Incrémente le compteur local de redémarrages simulés."""
        if self.coordinator.backend.read_only:
            raise ServiceValidationError(READ_ONLY_ERROR)
        await self.hass.async_add_executor_job(self.coordinator.backend.reboot)
        await self.coordinator.async_request_refresh()
