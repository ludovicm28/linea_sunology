"""Configuration de l'entrée LINEA Sunology."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_SIMULATION,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SIMULATION,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    PLATFORMS,
)
from .coordinator import LineaSunologyCoordinator
from .core import RealModeNotAuthorized, create_backend
from .runtime import LineaSunologyRuntimeData

_LOGGER = logging.getLogger(__name__)


def _get_scan_interval(entry: ConfigEntry) -> int:
    raw = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = DEFAULT_SCAN_INTERVAL
    return max(MIN_SCAN_INTERVAL, min(MAX_SCAN_INTERVAL, value))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configure l'entrée en mode simulation."""
    simulation = bool(
        entry.options.get(
            CONF_SIMULATION,
            entry.data.get(CONF_SIMULATION, DEFAULT_SIMULATION),
        )
    )
    try:
        backend = create_backend(simulation)
    except RealModeNotAuthorized as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = LineaSunologyCoordinator(
        hass,
        entry,
        backend,
        _get_scan_interval(entry),
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = LineaSunologyRuntimeData(
        coordinator=coordinator,
        backend=backend,
    )

    platforms = [Platform(platform) for platform in PLATFORMS]
    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    _LOGGER.info(
        "LINEA Sunology démarré en simulation (entry=%s, intervalle=%ss)",
        entry.entry_id,
        _get_scan_interval(entry),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Décharge les plateformes de l'entrée."""
    platforms = [Platform(platform) for platform in PLATFORMS]
    return await hass.config_entries.async_unload_platforms(entry, platforms)


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Recharge l'entrée après modification des options."""
    await hass.config_entries.async_reload(entry.entry_id)
