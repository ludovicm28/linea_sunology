"""Backend de lecture seule, sans Home Assistant et sans réseau.

Le backend ne connaît ni protocole constructeur ni client HTTP. Il reçoit une
fonction de lecture d'états et un mapping d'entités Sunology déjà présentes dans
Home Assistant, puis produit un instantané immuable. Toute valeur absente,
inconnue ou non convertible devient `None` : aucune valeur n'est inventée.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .const import (
    MODE_READ_ONLY,
    SOURCE_BATTERY_SOC,
    SOURCE_BATTERY_STATUS,
    SOURCE_EXPORT_ENERGY,
    SOURCE_GRID_POWER,
    SOURCE_IMPORT_ENERGY,
    SOURCE_MIN_SOC,
    SOURCE_PV_POWER,
    SOURCE_WORKING_MODE,
    STOREY_WORKING_MODES,
)
from .core import BatteryState, LineaSnapshot, StreamState

_LOGGER = logging.getLogger(__name__)

_UNAVAILABLE_STATES = frozenset({"unknown", "unavailable", "none", "null", ""})


@dataclass(frozen=True, slots=True)
class SourceState:
    """État brut d'une entité source, avec son unité éventuelle."""

    state: str
    unit: str | None = None


StateReader = Callable[[str], SourceState | None]


def _text(source: SourceState | None) -> str | None:
    """Retourne un texte exploitable, ou None si l'état est indisponible."""
    if source is None:
        return None
    value = str(source.state).strip()
    if value.lower() in _UNAVAILABLE_STATES:
        return None
    return value


def _number(source: SourceState | None) -> float | None:
    """Convertit un état en nombre fini, ou None."""
    text = _text(source)
    if text is None:
        return None
    try:
        value = float(text.replace(",", "."))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    return value


def _integer(source: SourceState | None) -> int | None:
    """Convertit un état en entier, ou None."""
    value = _number(source)
    if value is None:
        return None
    return int(value)


def _power_w(source: SourceState | None) -> float | None:
    """Convertit une puissance en watts selon l'unité publiée."""
    value = _number(source)
    if value is None or source is None:
        return None
    unit = (source.unit or "").strip()
    if unit == "W":
        return value
    if unit == "kW":
        return value * 1000
    return None


def _energy_kwh(source: SourceState | None) -> float | None:
    """Convertit une énergie en kilowattheures selon l'unité publiée."""
    value = _number(source)
    if value is None or source is None:
        return None
    unit = (source.unit or "").strip()
    if unit == "kWh":
        return value
    if unit == "Wh":
        return value / 1000
    if unit == "mWh":
        return value / 1_000_000
    if unit == "MWh":
        return value * 1000
    return None


def _working_mode(source: SourceState | None) -> str | None:
    """Normalise le mode Storey réel vers les valeurs officielles en majuscules."""
    text = _text(source)
    if text is None:
        return None
    mode = text.upper()
    if mode not in STOREY_WORKING_MODES:
        return None
    return mode


class ReadOnlyBackend:
    """Lit les états Sunology existants et refuse toute écriture."""

    def __init__(
        self,
        reader: StateReader,
        sources: Mapping[str, str],
    ) -> None:
        self._reader = reader
        self._sources = {
            key: entity_id
            for key, entity_id in sources.items()
            if isinstance(entity_id, str) and entity_id
        }

    @property
    def read_only(self) -> bool:
        """La lecture seule refuse toute écriture."""
        return True

    @property
    def snapshot_in_executor(self) -> bool:
        """La lecture des états Home Assistant reste dans la boucle asyncio."""
        return False

    def snapshot(self) -> LineaSnapshot:
        """Construit un instantané à partir des états actuels, sans écriture."""
        values = {
            key: self._read(key)
            for key in (
                SOURCE_BATTERY_SOC,
                SOURCE_BATTERY_STATUS,
                SOURCE_MIN_SOC,
                SOURCE_WORKING_MODE,
                SOURCE_PV_POWER,
                SOURCE_GRID_POWER,
                SOURCE_IMPORT_ENERGY,
                SOURCE_EXPORT_ENERGY,
            )
        }
        battery = BatteryState(
            soc=_integer(values[SOURCE_BATTERY_SOC]),
            status=_text(values[SOURCE_BATTERY_STATUS]),
            min_soc=_integer(values[SOURCE_MIN_SOC]),
            working_mode=_working_mode(values[SOURCE_WORKING_MODE]),
        )
        stream = StreamState(
            pv_power_w=_power_w(values[SOURCE_PV_POWER]),
            grid_power_w=_power_w(values[SOURCE_GRID_POWER]),
            import_energy_kwh=_energy_kwh(values[SOURCE_IMPORT_ENERGY]),
            export_energy_kwh=_energy_kwh(values[SOURCE_EXPORT_ENERGY]),
        )
        return LineaSnapshot(
            battery=battery,
            stream=stream,
            simulation=False,
            mode=MODE_READ_ONLY,
        )

    def _read(self, key: str) -> SourceState | None:
        """Lit une source sans laisser une erreur interrompre tout l'instantané."""
        entity_id = self._sources.get(key)
        if not entity_id:
            return None
        try:
            return self._reader(entity_id)
        except Exception:  # noqa: BLE001 - frontière de lecture défensive
            _LOGGER.debug(
                "Lecture impossible de la source %s (%s)",
                key,
                entity_id,
                exc_info=True,
            )
            return None
