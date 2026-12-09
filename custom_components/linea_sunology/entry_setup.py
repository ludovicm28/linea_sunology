"""Configuration de l'entrée LINEA Sunology."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_SOURCES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    MODE_READ_ONLY,
    PLATFORMS,
    SOURCE_KEYS,
)
from .coordinator import LineaSunologyCoordinator
from .core import (
    LineaBackend,
    RealModeNotAuthorized,
    SimulationBackend,
    resolve_mode,
)
from .readonly import ReadOnlyBackend
from .runtime import LineaSunologyRuntimeData
from .sources import build_state_reader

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


def _get_sources(entry: ConfigEntry) -> dict[str, str]:
    raw = entry.options.get(CONF_SOURCES, entry.data.get(CONF_SOURCES, {}))
    if not isinstance(raw, dict):
        return {}
    return {
        key: value
        for key, value in raw.items()
        if key in SOURCE_KEYS and isinstance(value, str) and value
    }


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configure l'entrée en simulation ou en lecture seule."""
    try:
        mode = resolve_mode(dict(entry.data), dict(entry.options))
    except RealModeNotAuthorized as err:
        raise ConfigEntryNotReady(str(err)) from err

    backend: LineaBackend
    if mode == MODE_READ_ONLY:
        sources = _get_sources(entry)
        missing = [key for key in SOURCE_KEYS if key not in sources]
        if missing:
            _LOGGER.warning(
                "LINEA Sunology en lecture seule sans source pour : %s",
                ", ".join(missing),
            )
        backend = ReadOnlyBackend(build_state_reader(hass), sources)
    else:
        backend = SimulationBackend()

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
        mode=mode,
    )

    platforms = [Platform(platform) for platform in PLATFORMS]
    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    _LOGGER.info(
        "LINEA Sunology démarré en mode %s (entry=%s, intervalle=%ss)",
        mode,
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
