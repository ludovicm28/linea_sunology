"""Tests purs du backend de simulation, sans Home Assistant ni réseau."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from custom_components.linea_sunology.const import (
    CONF_MODE,
    CONF_SIMULATION,
    MODE_READ_ONLY,
    MODE_SIMULATION,
    STOREY_WORKING_MODES,
)
from custom_components.linea_sunology.core import (
    InvalidSimulationCommand,
    RealModeNotAuthorized,
    SimulationBackend,
    create_backend,
    resolve_mode,
)


class SimulationBackendTest(unittest.TestCase):
    """Vérifie que la simulation reste locale et bornée."""

    def setUp(self) -> None:
        self.backend = SimulationBackend()

    def test_default_snapshot_is_simulation(self) -> None:
        snapshot = self.backend.snapshot()
        self.assertTrue(snapshot.simulation)
        self.assertEqual(snapshot.mode, MODE_SIMULATION)
        self.assertEqual(snapshot.battery.soc, 50)
        self.assertEqual(snapshot.battery.status, "SIMULATION")
        self.assertEqual(snapshot.battery.min_soc, 20)
        self.assertEqual(snapshot.battery.working_mode, "HUB_REMOTE")
        self.assertEqual(snapshot.battery.reboot_count, 0)
        self.assertIsNone(snapshot.battery.last_command)

    def test_min_soc_bounds_accepted(self) -> None:
        for value in (5, 100):
            state = self.backend.set_min_soc(value)
            self.assertEqual(state.min_soc, value)
            self.assertEqual(state.last_command, "set_min_soc")

    def test_min_soc_out_of_range_rejected(self) -> None:
        for value in (4, 101, -1):
            with self.assertRaises(InvalidSimulationCommand):
                self.backend.set_min_soc(value)
        self.assertEqual(self.backend.snapshot().battery.min_soc, 20)

    def test_official_modes_accepted(self) -> None:
        for mode in STOREY_WORKING_MODES:
            state = self.backend.set_working_mode(mode)
            self.assertEqual(state.working_mode, mode)

    def test_unknown_mode_rejected(self) -> None:
        with self.assertRaises(InvalidSimulationCommand):
            self.backend.set_working_mode("REAL_COMMAND")
        self.assertEqual(self.backend.snapshot().battery.working_mode, "HUB_REMOTE")

    def test_reboot_is_simulated(self) -> None:
        state = self.backend.reboot()
        self.assertEqual(state.status, "REBOOT_SIMULATED")
        self.assertEqual(state.reboot_count, 1)
        self.assertEqual(state.last_command, "reboot")

    def test_reset_restores_defaults(self) -> None:
        self.backend.set_min_soc(5)
        self.backend.set_working_mode("CUSTOM_REMOTE")
        self.backend.reboot()
        self.backend.reset()
        snapshot = self.backend.snapshot()
        self.assertEqual(snapshot.battery.min_soc, 20)
        self.assertEqual(snapshot.battery.working_mode, "HUB_REMOTE")
        self.assertEqual(snapshot.battery.reboot_count, 0)

    def test_snapshot_is_immutable(self) -> None:
        snapshot = self.backend.snapshot()
        with self.assertRaises(FrozenInstanceError):
            snapshot.battery.soc = 99  # type: ignore[misc]

    def test_real_mode_is_refused(self) -> None:
        with self.assertRaises(RealModeNotAuthorized):
            create_backend(False)

    def test_simulation_backend_created(self) -> None:
        backend = create_backend(True)
        self.assertIsInstance(backend, SimulationBackend)

    def test_legacy_simulation_entry_still_resolves(self) -> None:
        self.assertEqual(
            resolve_mode({CONF_SIMULATION: True}, {}),
            MODE_SIMULATION,
        )
        self.assertEqual(
            resolve_mode({CONF_SIMULATION: True}, {CONF_MODE: MODE_READ_ONLY}),
            MODE_READ_ONLY,
        )

    def test_read_only_mode_resolves(self) -> None:
        self.assertEqual(
            resolve_mode({CONF_MODE: MODE_READ_ONLY}, {}),
            MODE_READ_ONLY,
        )

    def test_unknown_mode_is_refused(self) -> None:
        with self.assertRaises(RealModeNotAuthorized):
            resolve_mode({CONF_MODE: "real"}, {})

    def test_legacy_real_entry_is_refused(self) -> None:
        with self.assertRaises(RealModeNotAuthorized):
            resolve_mode({CONF_SIMULATION: False}, {})


if __name__ == "__main__":
    unittest.main()
