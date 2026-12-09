"""Intégration LINEA Sunology.

Version 0.2.0 : simulation ou lecture seule des entités Sunology existantes.
Aucun pilotage réel. Les imports Home Assistant sont différés dans entry_setup.py
pour que core.py et readonly.py restent testables sans Home Assistant.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configure une entrée LINEA Sunology."""
    from .entry_setup import async_setup_entry as _async_setup_entry

    return await _async_setup_entry(hass, entry)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Décharge une entrée LINEA Sunology."""
    from .entry_setup import async_unload_entry as _async_unload_entry

    return await _async_unload_entry(hass, entry)


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Recharge une entrée LINEA Sunology."""
    from .entry_setup import async_reload_entry as _async_reload_entry

    await _async_reload_entry(hass, entry)
