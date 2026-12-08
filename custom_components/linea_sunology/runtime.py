"""Données d'exécution partagées entre les plateformes."""

from __future__ import annotations

from dataclasses import dataclass

from .coordinator import LineaSunologyCoordinator
from .core import SimulationBackend


@dataclass(slots=True)
class LineaSunologyRuntimeData:
    """Coordinateur et backend associés à une entrée configurée."""

    coordinator: LineaSunologyCoordinator
    backend: SimulationBackend
