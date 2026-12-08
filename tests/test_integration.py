"""Tests d'intégration Home Assistant du squelette LINEA Sunology.

Ces tests utilisent le harnais pytest-homeassistant-custom-component dans un
environnement isolé. Ils ne contactent ni LINEA, ni une batterie, ni le cloud.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.linea_sunology.const import (
    CONF_SCAN_INTERVAL,
    CONF_SIMULATION,
    DOMAIN,
)

DATA = {CONF_SIMULATION: True, CONF_SCAN_INTERVAL: 30}


async def _setup_entry(hass) -> MockConfigEntry:
    """Crée et charge une entrée de simulation."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="LINEA Sunology",
        data=DATA,
        unique_id=DOMAIN,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entity_id(registry, entity_domain: str, entry: MockConfigEntry, suffix: str):
    """Retourne l'entity_id correspondant à un unique_id connu."""
    return registry.async_get_entity_id(
        entity_domain,
        DOMAIN,
        f"{entry.entry_id}_{suffix}",
    )


async def test_config_flow_creates_simulation_entry(hass):
    """Le formulaire crée une entrée en simulation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "user"},
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        DATA,
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "LINEA Sunology"
    assert result["data"][CONF_SIMULATION] is True

    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].state is ConfigEntryState.LOADED


async def test_real_mode_is_rejected(hass):
    """Le mode réel est refusé par le config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "user"},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_SIMULATION: False, CONF_SCAN_INTERVAL: 30},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "simulation_required"}
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_entities_and_initial_values(hass):
    """Les dix entités de simulation sont créées avec les valeurs par défaut."""
    entry = await _setup_entry(hass)
    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)

    assert len(entities) == 10

    soc_id = _entity_id(registry, "sensor", entry, "battery_soc")
    status_id = _entity_id(registry, "sensor", entry, "battery_status")
    simulation_id = _entity_id(registry, "sensor", entry, "simulation")
    min_soc_id = _entity_id(registry, "number", entry, "storey_min_soc")
    mode_id = _entity_id(registry, "select", entry, "storey_working_mode")
    reboot_id = _entity_id(registry, "button", entry, "storey_reboot")

    assert soc_id is not None
    assert status_id is not None
    assert simulation_id is not None
    assert min_soc_id is not None
    assert mode_id is not None
    assert reboot_id is not None

    assert hass.states.get(soc_id).state == "50"
    assert hass.states.get(status_id).state == "SIMULATION"
    assert hass.states.get(simulation_id).state == "oui"
    assert float(hass.states.get(min_soc_id).state) == 20.0
    assert hass.states.get(mode_id).state == "HUB_REMOTE"


async def test_number_sets_min_soc(hass):
    """Le nombre modifie uniquement le SoC minimum simulé."""
    entry = await _setup_entry(hass)
    registry = er.async_get(hass)
    min_soc_id = _entity_id(registry, "number", entry, "storey_min_soc")

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": min_soc_id, "value": 60},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert float(hass.states.get(min_soc_id).state) == 60.0
    assert entry.runtime_data.backend.snapshot().battery.min_soc == 60


async def test_select_sets_working_mode(hass):
    """Le sélecteur modifie uniquement le mode de travail simulé."""
    entry = await _setup_entry(hass)
    registry = er.async_get(hass)
    mode_id = _entity_id(registry, "select", entry, "storey_working_mode")

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": mode_id, "option": "CUSTOM_REMOTE"},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert hass.states.get(mode_id).state == "CUSTOM_REMOTE"
    assert entry.runtime_data.backend.snapshot().battery.working_mode == "CUSTOM_REMOTE"


async def test_button_reboot_is_simulated(hass):
    """Le bouton incrémente le compteur local sans commande réelle."""
    entry = await _setup_entry(hass)
    registry = er.async_get(hass)
    reboot_id = _entity_id(registry, "button", entry, "storey_reboot")
    status_id = _entity_id(registry, "sensor", entry, "battery_status")

    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": reboot_id},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert hass.states.get(status_id).state == "REBOOT_SIMULATED"
    assert entry.runtime_data.backend.snapshot().battery.reboot_count == 1


async def test_unload_and_reload_entry(hass):
    """L'entrée se décharge et se recharge proprement."""
    entry = await _setup_entry(hass)
    registry = er.async_get(hass)
    entities_before = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities_before) == 10

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    entities_after = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities_after) == 10
