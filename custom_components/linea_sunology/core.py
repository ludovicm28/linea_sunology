"""Logique de simulation pure, sans dépendance à Home Assistant.

Ce module est volontairement isolé : il peut être testé sans Home Assistant,
sans réseau et sans matériel. Il ne contient aucun appel HTTP, websocket ou
commande constructeur. Le mode « lecture seule » vit dans `readonly.py` et
lit uniquement des états fournis par Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from threading import Lock
from typing import Protocol

from .const import (
    CONF_MODE,
    CONF_SIMULATION,
    DEFAULT_SIMULATION,
    MODE_SIMULATION,
    MODES,
    STOREY_MIN_SOC_MAX,
    STOREY_MIN_SOC_MIN,
    STOREY_WORKING_MODES,
)


class RealModeNotAuthorized(RuntimeError):
    """Levée tant que le pilotage réel n'est pas explicitement autorisé."""


class InvalidSimulationCommand(ValueError):
    """Commande de simulation invalide."""


@dataclass(frozen=True, slots=True)
class BatteryState:
    """État d'une batterie STOREY, simulé ou lu depuis Home Assistant."""

    soc: int | None = 50
    status: str | None = "SIMULATION"
    min_soc: int | None = 20
    working_mode: str | None = "HUB_REMOTE"
    reboot_count: int = 0
    last_command: str | None = None


@dataclass(frozen=True, slots=True)
class StreamState:
    """État d'un STREAM Connect / Meter, simulé ou lu depuis Home Assistant."""

    pv_power_w: float | None = 0.0
    grid_power_w: float | None = 0.0
    import_energy_kwh: float | None = 0.0
    export_energy_kwh: float | None = 0.0


@dataclass(frozen=True, slots=True)
class LineaSnapshot:
    """Photographie cohérente de l'état simulé ou lu en lecture seule."""

    battery: BatteryState
    stream: StreamState
    simulation: bool = True
    mode: str = MODE_SIMULATION


class LineaBackend(Protocol):
    """Interface commune aux backends simulation et lecture seule."""

    @property
    def read_only(self) -> bool:
        """Indique si le backend refuse toute écriture."""
        ...

    @property
    def snapshot_in_executor(self) -> bool:
        """Indique si la lecture doit être déportée dans un thread."""
        ...

    def snapshot(self) -> LineaSnapshot:
        """Retourne un instantané immuable."""
        ...


class SimulationBackend:
    """Backend déterministe, sans réseau et sans commande réelle."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._battery = BatteryState()
        self._stream = StreamState()

    @property
    def read_only(self) -> bool:
        """La simulation accepte des écritures locales."""
        return False

    @property
    def snapshot_in_executor(self) -> bool:
        """Le verrou de simulation est lu hors de la boucle asyncio."""
        return True

    def snapshot(self) -> LineaSnapshot:
        """Retourne un instantané immuable."""
        with self._lock:
            return LineaSnapshot(
                battery=self._battery,
                stream=self._stream,
                simulation=True,
                mode=MODE_SIMULATION,
            )

    def set_min_soc(self, value: int) -> BatteryState:
        """Modifie le SoC minimum dans la plage officielle 5–100 %."""
        value = int(value)
        if not STOREY_MIN_SOC_MIN <= value <= STOREY_MIN_SOC_MAX:
            raise InvalidSimulationCommand(
                f"SoC minimum hors plage : {value} "
                f"({STOREY_MIN_SOC_MIN}–{STOREY_MIN_SOC_MAX})"
            )
        with self._lock:
            self._battery = replace(
                self._battery,
                min_soc=value,
                last_command="set_min_soc",
            )
            return self._battery

    def set_working_mode(self, mode: str) -> BatteryState:
        """Modifie le mode de travail parmi les modes officiels connus."""
        if mode not in STOREY_WORKING_MODES:
            raise InvalidSimulationCommand(f"Mode de travail inconnu : {mode}")
        with self._lock:
            self._battery = replace(
                self._battery,
                working_mode=mode,
                last_command="set_working_mode",
            )
            return self._battery

    def reboot(self) -> BatteryState:
        """Simule un redémarrage : aucun ordre n'est envoyé au matériel."""
        with self._lock:
            self._battery = replace(
                self._battery,
                status="REBOOT_SIMULATED",
                reboot_count=self._battery.reboot_count + 1,
                last_command="reboot",
            )
            return self._battery

    def reset(self) -> None:
        """Réinitialise l'état simulé."""
        with self._lock:
            self._battery = BatteryState()
            self._stream = StreamState()


def resolve_mode(data: dict, options: dict) -> str:
    """Résout le mode d'une entrée, avec compatibilité 0.1.0.

    L'ancienne entrée ne contient que `simulation: true`. Elle reste donc en
    simulation après mise à jour. Un mode inconnu, ou une ancienne entrée
    explicitement non simulée, est refusé : le pilotage réel n'est pas autorisé.
    """
    raw = options.get(CONF_MODE, data.get(CONF_MODE))
    if raw in MODES:
        return str(raw)
    if raw is not None:
        raise RealModeNotAuthorized(
            f"Mode inconnu ou non autorisé : {raw}. "
            "Seuls la simulation et la lecture seule sont autorisés."
        )

    simulation = options.get(
        CONF_SIMULATION,
        data.get(CONF_SIMULATION, DEFAULT_SIMULATION),
    )
    if not simulation:
        raise RealModeNotAuthorized(
            "Le pilotage réel n'est pas autorisé. "
            "Utilisez la simulation ou la lecture seule."
        )
    return MODE_SIMULATION


def create_backend(simulation: bool) -> SimulationBackend:
    """Crée le backend de simulation autorisé.

    Le mode réel est refusé explicitement : cette version ne doit jamais pouvoir
    envoyer une commande à une batterie, même par erreur de configuration.
    """
    if not simulation:
        raise RealModeNotAuthorized(
            "Le pilotage réel n'est pas autorisé. "
            "Utilisez la simulation ou la lecture seule."
        )
    return SimulationBackend()
