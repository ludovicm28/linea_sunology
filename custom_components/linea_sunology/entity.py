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
    def simulation(self) -> bool:
        """Indique si l'entrée courante est en simulation."""
        return bool(self.coordinator.data and self.coordinator.data.simulation)

    def mode_name(self, base: str) -> str:
        """Ajoute le suffixe « simulation » uniquement dans ce mode."""
        return f"{base} (simulation)" if self.simulation else base

    @property
    def device_info(self) -> DeviceInfo:
        """Décrit l'appareil logique et son mode de fonctionnement."""
        model = (
            "Orchestration Sunology (simulation)"
            if self.simulation
            else "Orchestration Sunology (lecture seule)"
        )
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name="LINEA Sunology",
            manufacturer="LINEA",
            model=model,
            sw_version=VERSION,
        )
