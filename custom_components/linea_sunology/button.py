"""Bouton de simulation : redémarrage Storey."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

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
    """Redémarrage simulé : aucun ordre n'est envoyé au matériel."""

    _attr_name = "Redémarrer STOREY (simulation)"
    _attr_icon = "mdi:restart"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_storey_reboot"

    async def async_press(self) -> None:
        """Incrémente le compteur local de redémarrages simulés."""
        await self.hass.async_add_executor_job(self.coordinator.backend.reboot)
        await self.coordinator.async_request_refresh()
