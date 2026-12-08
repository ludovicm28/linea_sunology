"""Logique de simulation pure, sans dépendance à Home Assistant.

Ce module est volontairement isolé : il peut être testé sans Home Assistant,
sans réseau et sans matériel. Il ne contient aucun appel HTTP, websocket ou
commande constructeur.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from threading import Lock

from .const import (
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
    """État simulé d'une batterie STOREY."""

    soc: int = 50
    status: str = "SIMULATION"
    min_soc: int = 20
    working_mode: str = "HUB_REMOTE"
    reboot_count: int = 0
    last_command: str | None = None


@dataclass(frozen=True, slots=True)
class StreamState:
    """État simulé d'un STREAM Connect / Meter."""

    pv_power_w: float = 0.0
    grid_power_w: float = 0.0
    import_energy_kwh: float = 0.0
    export_energy_kwh: float = 0.0


@dataclass(frozen=True, slots=True)
class LineaSnapshot:
    """Photographie cohérente de l'état simulé."""

    battery: BatteryState
    stream: StreamState
    simulation: bool = True


class SimulationBackend:
    """Backend déterministe, sans réseau et sans commande réelle."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._battery = BatteryState()
        self._stream = StreamState()

    def snapshot(self) -> LineaSnapshot:
        """Retourne un instantané immuable."""
        with self._lock:
            return LineaSnapshot(
                battery=self._battery,
                stream=self._stream,
                simulation=True,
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


def create_backend(simulation: bool) -> SimulationBackend:
    """Crée le backend autorisé.

    Le mode réel est refusé explicitement : la Phase 1 ne doit jamais pouvoir
    envoyer une commande à une batterie, même par erreur de configuration.
    """
    if not simulation:
        raise RealModeNotAuthorized(
            "Le pilotage réel n'est pas autorisé en Phase 1. "
            "Utilisez le mode simulation."
        )
    return SimulationBackend()
