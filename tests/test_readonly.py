"""Tests purs du backend de lecture seule, sans Home Assistant ni réseau."""

from __future__ import annotations

import unittest

from custom_components.linea_sunology.const import (
    MODE_READ_ONLY,
    SOURCE_BATTERY_SOC,
    SOURCE_BATTERY_STATUS,
    SOURCE_EXPORT_ENERGY,
    SOURCE_GRID_POWER,
    SOURCE_IMPORT_ENERGY,
    SOURCE_MIN_SOC,
    SOURCE_PV_POWER,
    SOURCE_WORKING_MODE,
)
from custom_components.linea_sunology.readonly import ReadOnlyBackend, SourceState

SOURCES = {
    SOURCE_BATTERY_SOC: "sensor.soc",
    SOURCE_BATTERY_STATUS: "sensor.status",
    SOURCE_MIN_SOC: "number.min_soc",
    SOURCE_WORKING_MODE: "select.mode",
    SOURCE_PV_POWER: "sensor.pv",
    SOURCE_GRID_POWER: "sensor.grid",
    SOURCE_IMPORT_ENERGY: "sensor.import",
    SOURCE_EXPORT_ENERGY: "sensor.export",
}


def _reader(values: dict[str, SourceState | None]):
    return lambda entity_id: values.get(entity_id)


class ReadOnlyBackendTest(unittest.TestCase):
    """Vérifie que la lecture seule convertit sans inventer de valeur."""

    def test_full_snapshot_is_real(self) -> None:
        backend = ReadOnlyBackend(
            _reader(
                {
                    "sensor.soc": SourceState("37", "%"),
                    "sensor.status": SourceState("DISCHARGING"),
                    "number.min_soc": SourceState("5", "%"),
                    "select.mode": SourceState("hub_remote"),
                    "sensor.pv": SourceState("1234.5", "W"),
                    "sensor.grid": SourceState("-812", "W"),
                    "sensor.import": SourceState("3422600", "Wh"),
                    "sensor.export": SourceState("3006060", "Wh"),
                }
            ),
            SOURCES,
        )
        snapshot = backend.snapshot()

        self.assertTrue(backend.read_only)
        self.assertFalse(backend.snapshot_in_executor)
        self.assertFalse(snapshot.simulation)
        self.assertEqual(snapshot.mode, MODE_READ_ONLY)
        self.assertEqual(snapshot.battery.soc, 37)
        self.assertEqual(snapshot.battery.status, "DISCHARGING")
        self.assertEqual(snapshot.battery.min_soc, 5)
        self.assertEqual(snapshot.battery.working_mode, "HUB_REMOTE")
        self.assertEqual(snapshot.stream.pv_power_w, 1234.5)
        self.assertEqual(snapshot.stream.grid_power_w, -812.0)
        self.assertAlmostEqual(snapshot.stream.import_energy_kwh, 3422.6)
        self.assertAlmostEqual(snapshot.stream.export_energy_kwh, 3006.06)

    def test_unavailable_and_unknown_are_none(self) -> None:
        backend = ReadOnlyBackend(
            _reader(
                {
                    "sensor.soc": SourceState("unavailable"),
                    "sensor.status": SourceState("unknown"),
                    "number.min_soc": SourceState("unavailable", "%"),
                    "select.mode": SourceState("unknown"),
                    "sensor.pv": SourceState("unavailable", "W"),
                    "sensor.grid": SourceState("unknown", "W"),
                    "sensor.import": SourceState("unavailable", "Wh"),
                    "sensor.export": SourceState("unknown", "Wh"),
                }
            ),
            SOURCES,
        )
        snapshot = backend.snapshot()

        self.assertIsNone(snapshot.battery.soc)
        self.assertIsNone(snapshot.battery.status)
        self.assertIsNone(snapshot.battery.min_soc)
        self.assertIsNone(snapshot.battery.working_mode)
        self.assertIsNone(snapshot.stream.pv_power_w)
        self.assertIsNone(snapshot.stream.grid_power_w)
        self.assertIsNone(snapshot.stream.import_energy_kwh)
        self.assertIsNone(snapshot.stream.export_energy_kwh)

    def test_missing_sources_are_none(self) -> None:
        backend = ReadOnlyBackend(_reader({}), {})
        snapshot = backend.snapshot()

        self.assertIsNone(snapshot.battery.soc)
        self.assertIsNone(snapshot.battery.status)
        self.assertIsNone(snapshot.stream.pv_power_w)
        self.assertIsNone(snapshot.stream.export_energy_kwh)

    def test_energy_units_are_converted(self) -> None:
        cases = {
            "3422.6": ("kWh", 3422.6),
            "3422600": ("Wh", 3422.6),
            "3422600000": ("mWh", 3422.6),
            "3.4226": ("MWh", 3422.6),
        }
        for state, (unit, expected) in cases.items():
            with self.subTest(unit=unit):
                backend = ReadOnlyBackend(
                    _reader(
                        {
                            "sensor.import": SourceState(state, unit),
                        }
                    ),
                    {SOURCE_IMPORT_ENERGY: "sensor.import"},
                )
                snapshot = backend.snapshot()
                self.assertAlmostEqual(
                    snapshot.stream.import_energy_kwh,
                    expected,
                )

    def test_power_units_are_converted(self) -> None:
        backend = ReadOnlyBackend(
            _reader(
                {
                    "sensor.pv": SourceState("1.5", "kW"),
                    "sensor.grid": SourceState("812", "W"),
                }
            ),
            {
                SOURCE_PV_POWER: "sensor.pv",
                SOURCE_GRID_POWER: "sensor.grid",
            },
        )
        snapshot = backend.snapshot()

        self.assertEqual(snapshot.stream.pv_power_w, 1500.0)
        self.assertEqual(snapshot.stream.grid_power_w, 812.0)

    def test_unknown_unit_is_none(self) -> None:
        backend = ReadOnlyBackend(
            _reader(
                {
                    "sensor.pv": SourceState("1234", "VA"),
                    "sensor.import": SourceState("3422600", "J"),
                }
            ),
            {
                SOURCE_PV_POWER: "sensor.pv",
                SOURCE_IMPORT_ENERGY: "sensor.import",
            },
        )
        snapshot = backend.snapshot()

        self.assertIsNone(snapshot.stream.pv_power_w)
        self.assertIsNone(snapshot.stream.import_energy_kwh)

    def test_unknown_working_mode_is_none(self) -> None:
        backend = ReadOnlyBackend(
            _reader({"select.mode": SourceState("NOT_A_MODE")}),
            {SOURCE_WORKING_MODE: "select.mode"},
        )
        snapshot = backend.snapshot()

        self.assertIsNone(snapshot.battery.working_mode)

    def test_reader_exception_is_contained(self) -> None:
        def broken_reader(entity_id: str) -> SourceState | None:
            raise RuntimeError("source cassée")

        backend = ReadOnlyBackend(broken_reader, SOURCES)
        snapshot = backend.snapshot()

        self.assertIsNone(snapshot.battery.soc)
        self.assertIsNone(snapshot.stream.import_energy_kwh)


if __name__ == "__main__":
    unittest.main()
