"""Tests d'intégration Home Assistant de LINEA Sunology.

Ces tests utilisent le harnais pytest-homeassistant-custom-component dans un
environnement isolé. Ils ne contactent ni LINEA, ni une batterie, ni le cloud.
Les sources « lecture seule » sont de simples états Home Assistant simulés.
"""

from __future__ import annotations

import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.linea_sunology.const import (
    CONF_MODE,
    CONF_SCAN_INTERVAL,
    CONF_SIMULATION,
    CONF_SOURCES,
    DOMAIN,
    MODE_READ_ONLY,
    MODE_SIMULATION,
    SOURCE_BATTERY_SOC,
    SOURCE_BATTERY_STATUS,
    SOURCE_EXPORT_ENERGY,
    SOURCE_GRID_POWER,
    SOURCE_IMPORT_ENERGY,
    SOURCE_MIN_SOC,
    SOURCE_PV_POWER,
    SOURCE_WORKING_MODE,
)

SIMULATION_DATA = {CONF_MODE: MODE_SIMULATION, CONF_SCAN_INTERVAL: 30}

READ_ONLY_SOURCES = {
    SOURCE_BATTERY_SOC: "sensor.sunology_battery_soc",
    SOURCE_BATTERY_STATUS: "sensor.sunology_battery_status",
    SOURCE_MIN_SOC: "number.sunology_min_soc",
    SOURCE_WORKING_MODE: "select.sunology_working_mode",
    SOURCE_PV_POWER: "sensor.sunology_pv_power",
    SOURCE_GRID_POWER: "sensor.sunology_grid_power",
    SOURCE_IMPORT_ENERGY: "sensor.sunology_import_energy",
    SOURCE_EXPORT_ENERGY: "sensor.sunology_export_energy",
}

READ_ONLY_DATA = {
    CONF_MODE: MODE_READ_ONLY,
    CONF_SCAN_INTERVAL: 30,
    CONF_SOURCES: READ_ONLY_SOURCES,
}


def _set_source_states(hass, skip: str | None = None) -> None:
    """Crée les huit états sources réels simulés, sauf une clé si demandé."""
    values = {
        SOURCE_BATTERY_SOC: ("37", "%"),
        SOURCE_BATTERY_STATUS: ("DISCHARGING", None),
        SOURCE_MIN_SOC: ("5", "%"),
        SOURCE_WORKING_MODE: ("hub_remote", None),
        SOURCE_PV_POWER: ("1234.5", "W"),
        SOURCE_GRID_POWER: ("-812", "W"),
        SOURCE_IMPORT_ENERGY: ("3422600", "Wh"),
        SOURCE_EXPORT_ENERGY: ("3006060", "Wh"),
    }
    for key, (state, unit) in values.items():
        if key == skip:
            continue
        attributes = {"unit_of_measurement": unit} if unit else {}
        hass.states.async_set(READ_ONLY_SOURCES[key], state, attributes)


async def _setup_entry(
    hass,
    data: dict | None = None,
    unique_id: str = DOMAIN,
) -> MockConfigEntry:
    """Crée et charge une entrée avec les données fournies."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="LINEA Sunology",
        data=SIMULATION_DATA if data is None else data,
        unique_id=unique_id,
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
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        SIMULATION_DATA,
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "LINEA Sunology"
    assert result["data"][CONF_MODE] == MODE_SIMULATION
    assert result["data"][CONF_SIMULATION] is True

    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].state is ConfigEntryState.LOADED


async def test_config_flow_creates_read_only_entry(hass):
    """Le formulaire crée une entrée en lecture seule avec ses sources."""
    _set_source_states(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "user"},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_MODE: MODE_READ_ONLY, CONF_SCAN_INTERVAL: 30},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "sources"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        READ_ONLY_SOURCES,
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODE] == MODE_READ_ONLY
    assert result["data"][CONF_SIMULATION] is False
    assert result["data"][CONF_SOURCES] == READ_ONLY_SOURCES

    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.state is ConfigEntryState.LOADED
    registry = er.async_get(hass)
    soc_id = _entity_id(registry, "sensor", entry, "battery_soc")
    assert hass.states.get(soc_id).state == "37"
    mode_id = _entity_id(registry, "sensor", entry, "simulation")
    assert hass.states.get(mode_id).state == "lecture seule"


async def test_config_flow_rejects_invalid_source(hass):
    """Le formulaire refuse une source introuvable."""
    _set_source_states(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "user"},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_MODE: MODE_READ_ONLY, CONF_SCAN_INTERVAL: 30},
    )
    invalid = dict(READ_ONLY_SOURCES)
    invalid[SOURCE_PV_POWER] = "sensor.introuvable"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        invalid,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "sources"
    assert result["errors"] == {"base": "invalid_source"}
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_legacy_simulation_entry_loads(hass):
    """Une entrée 0.1.0 sans champ mode reste en simulation."""
    entry = await _setup_entry(
        hass,
        data={CONF_SIMULATION: True, CONF_SCAN_INTERVAL: 30},
    )
    registry = er.async_get(hass)
    mode_id = _entity_id(registry, "sensor", entry, "simulation")
    assert hass.states.get(mode_id).state == "simulation"


async def test_legacy_real_entry_is_refused(hass):
    """Une ancienne entrée explicitement réelle est refusée."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="LINEA Sunology",
        data={CONF_SIMULATION: False, CONF_SCAN_INTERVAL: 30},
        unique_id=DOMAIN,
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_simulation_entities_and_initial_values(hass):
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
    assert hass.states.get(simulation_id).state == "simulation"
    assert float(hass.states.get(min_soc_id).state) == 20.0
    assert hass.states.get(mode_id).state == "HUB_REMOTE"
    assert hass.states.get(reboot_id).state != "unavailable"


async def test_read_only_entities_and_real_values(hass):
    """Les entités reflètent les huit états Sunology, sans écriture."""
    _set_source_states(hass)
    entry = await _setup_entry(hass, data=READ_ONLY_DATA)
    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entities) == 10

    soc_id = _entity_id(registry, "sensor", entry, "battery_soc")
    status_id = _entity_id(registry, "sensor", entry, "battery_status")
    pv_id = _entity_id(registry, "sensor", entry, "stream_pv_power")
    grid_id = _entity_id(registry, "sensor", entry, "stream_grid_power")
    import_id = _entity_id(registry, "sensor", entry, "stream_import_energy")
    export_id = _entity_id(registry, "sensor", entry, "stream_export_energy")
    mode_id = _entity_id(registry, "sensor", entry, "simulation")
    min_soc_id = _entity_id(registry, "number", entry, "storey_min_soc")
    working_mode_id = _entity_id(
        registry,
        "select",
        entry,
        "storey_working_mode",
    )
    reboot_id = _entity_id(registry, "button", entry, "storey_reboot")

    assert hass.states.get(soc_id).state == "37"
    assert hass.states.get(status_id).state == "DISCHARGING"
    assert float(hass.states.get(pv_id).state) == 1234.5
    assert float(hass.states.get(grid_id).state) == -812.0
    assert float(hass.states.get(import_id).state) == pytest.approx(3422.6)
    assert float(hass.states.get(export_id).state) == pytest.approx(3006.06)
    assert hass.states.get(mode_id).state == "lecture seule"
    assert float(hass.states.get(min_soc_id).state) == 5.0
    assert hass.states.get(working_mode_id).state == "HUB_REMOTE"
    assert hass.states.get(reboot_id).state == "unavailable"


async def test_read_only_refuses_number_and_select_writes(hass):
    """Le nombre et le sélecteur refusent toute écriture en lecture seule."""
    _set_source_states(hass)
    entry = await _setup_entry(hass, data=READ_ONLY_DATA)
    registry = er.async_get(hass)
    min_soc_id = _entity_id(registry, "number", entry, "storey_min_soc")
    working_mode_id = _entity_id(
        registry,
        "select",
        entry,
        "storey_working_mode",
    )

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": min_soc_id, "value": 60},
            blocking=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": working_mode_id, "option": "CUSTOM_REMOTE"},
            blocking=True,
        )
    await hass.async_block_till_done()

    assert float(hass.states.get(min_soc_id).state) == 5.0
    assert hass.states.get(working_mode_id).state == "HUB_REMOTE"
    assert hass.states.get(READ_ONLY_SOURCES[SOURCE_MIN_SOC]).state == "5"
    assert (
        hass.states.get(READ_ONLY_SOURCES[SOURCE_WORKING_MODE]).state
        == "hub_remote"
    )


async def test_read_only_missing_source_is_unavailable(hass):
    """Une source absente rend uniquement le capteur concerné indisponible."""
    _set_source_states(hass, skip=SOURCE_GRID_POWER)
    entry = await _setup_entry(hass, data=READ_ONLY_DATA)
    registry = er.async_get(hass)
    grid_id = _entity_id(registry, "sensor", entry, "stream_grid_power")
    soc_id = _entity_id(registry, "sensor", entry, "battery_soc")

    assert hass.states.get(grid_id).state == "unavailable"
    assert hass.states.get(soc_id).state == "37"


async def test_options_flow_switches_to_read_only(hass):
    """Les options permettent de passer de la simulation à la lecture seule."""
    entry = await _setup_entry(hass)
    _set_source_states(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_MODE: MODE_READ_ONLY, CONF_SCAN_INTERVAL: 30},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "sources"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        READ_ONLY_SOURCES,
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options[CONF_MODE] == MODE_READ_ONLY
    registry = er.async_get(hass)
    soc_id = _entity_id(registry, "sensor", entry, "battery_soc")
    mode_id = _entity_id(registry, "sensor", entry, "simulation")
    assert hass.states.get(soc_id).state == "37"
    assert hass.states.get(mode_id).state == "lecture seule"


async def test_number_sets_min_soc_in_simulation(hass):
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


async def test_select_sets_working_mode_in_simulation(hass):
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
    assert (
        entry.runtime_data.backend.snapshot().battery.working_mode
        == "CUSTOM_REMOTE"
    )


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
