"""Base commune des entités LINEA Sunology."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, VERSION
from .coordinator import LineaSunologyCoordinator


class LineaSunologyEntity(CoordinatorEntity[LineaSunologyCoordinator]):
    """Entité rattachée au coordinateur et à l'appareil LINEA Sunology."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: LineaSunologyCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        """Décrit l'appareil logique de simulation."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name="LINEA Sunology",
            manufacturer="LINEA",
            model="Orchestration Sunology (simulation)",
            sw_version=VERSION,
        )
