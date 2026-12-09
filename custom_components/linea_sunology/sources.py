"""Découverte des sources Sunology et lecture des états Home Assistant.

Aucun accès réseau, aucun service, aucune écriture : ce module se contente de
lire le registre des entités et la machine d'état de Home Assistant.
"""

from __future__ import annotations

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import (
    SOURCE_BATTERY_SOC,
    SOURCE_BATTERY_STATUS,
    SOURCE_DOMAINS,
    SOURCE_EXPORT_ENERGY,
    SOURCE_GRID_POWER,
    SOURCE_IMPORT_ENERGY,
    SOURCE_KEYS,
    SOURCE_MIN_SOC,
    SOURCE_PV_POWER,
    SOURCE_WORKING_MODE,
)
from .readonly import SourceState, StateReader


def build_state_reader(hass: HomeAssistant) -> StateReader:
    """Retourne une fonction de lecture de la machine d'état, sans écriture."""

    def read(entity_id: str) -> SourceState | None:
        state = hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        return SourceState(
            state=state.state,
            unit=unit if isinstance(unit, str) else None,
        )

    return read


def discover_sources(hass: HomeAssistant) -> dict[str, str]:
    """Découvre les entités Sunology par leurs `unique_id` connus.

    Les motifs reposent sur les `unique_id` de l'intégration officielle 1.5.0,
    pas sur les noms affichés ni sur les `entity_id`, qui peuvent être renommés.
    """
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)
    found: dict[str, str] = {}
    battery_soc_candidates: list[er.RegistryEntry] = []

    entries = sorted(
        entity_registry.entities.values(),
        key=lambda entry: entry.entity_id,
    )
    for entry in entries:
        if entry.platform != "sunology" or entry.disabled_by is not None:
            continue
        unique_id = entry.unique_id or ""
        if unique_id.startswith("status_"):
            found.setdefault(SOURCE_BATTERY_STATUS, entry.entity_id)
        elif unique_id.startswith("storeyminsoc_"):
            found.setdefault(SOURCE_MIN_SOC, entry.entity_id)
        elif unique_id.startswith("storeyworkingmode_"):
            found.setdefault(SOURCE_WORKING_MODE, entry.entity_id)
        elif unique_id.startswith("power_p2_reversed_"):
            found.setdefault(SOURCE_PV_POWER, entry.entity_id)
        elif unique_id.startswith("power_p3_reversed_"):
            found.setdefault(SOURCE_GRID_POWER, entry.entity_id)
        elif unique_id.startswith("total_import_all_"):
            found.setdefault(SOURCE_IMPORT_ENERGY, entry.entity_id)
        elif unique_id.startswith("total_export_all_"):
            found.setdefault(SOURCE_EXPORT_ENERGY, entry.entity_id)
        elif unique_id.startswith("batpct_"):
            battery_soc_candidates.append(entry)

    for entry in battery_soc_candidates:
        device = (
            device_registry.async_get(entry.device_id)
            if entry.device_id is not None
            else None
        )
        if device is not None and (device.model or "").lower() == "storey master":
            found[SOURCE_BATTERY_SOC] = entry.entity_id
            break
    if SOURCE_BATTERY_SOC not in found and len(battery_soc_candidates) == 1:
        found[SOURCE_BATTERY_SOC] = battery_soc_candidates[0].entity_id

    return {key: found[key] for key in SOURCE_KEYS if key in found}


def invalid_source_keys(hass: HomeAssistant, sources: dict) -> list[str]:
    """Retourne les clés manquantes, mal typées ou introuvables."""
    entity_registry = er.async_get(hass)
    invalid: list[str] = []
    for key in SOURCE_KEYS:
        entity_id = sources.get(key)
        if not isinstance(entity_id, str) or not entity_id:
            invalid.append(key)
            continue
        domain, _, object_id = entity_id.partition(".")
        if not object_id or domain != SOURCE_DOMAINS[key]:
            invalid.append(key)
            continue
        if (
            entity_registry.async_get(entity_id) is None
            and hass.states.get(entity_id) is None
        ):
            invalid.append(key)
    return invalid
