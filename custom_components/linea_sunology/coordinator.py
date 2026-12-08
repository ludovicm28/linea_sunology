"""Coordinateur de lecture de l'état simulé."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import DOMAIN
from .core import LineaSnapshot, SimulationBackend

_LOGGER = logging.getLogger(__name__)


class LineaSunologyCoordinator(DataUpdateCoordinator[LineaSnapshot]):
    """Lit périodiquement le backend simulé, sans aucun accès réseau."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        backend: SimulationBackend,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=scan_interval),
            config_entry=entry,
        )
        self.entry = entry
        self.backend = backend

    async def _async_update_data(self) -> LineaSnapshot:
        """Retourne un instantané cohérent du backend."""
        try:
            return await self.hass.async_add_executor_job(self.backend.snapshot)
        except Exception as err:  # noqa: BLE001 - frontière du coordinateur
            raise UpdateFailed(
                f"Lecture de l'état simulé impossible : {err}"
            ) from err
