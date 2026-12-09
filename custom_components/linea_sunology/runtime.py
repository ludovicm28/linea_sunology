"""Données d'exécution partagées entre les plateformes."""

from __future__ import annotations

from dataclasses import dataclass

from .coordinator import LineaSunologyCoordinator
from .core import LineaBackend


@dataclass(slots=True)
class LineaSunologyRuntimeData:
    """Coordinateur, backend et mode associés à une entrée configurée."""

    coordinator: LineaSunologyCoordinator
    backend: LineaBackend
    mode: str
