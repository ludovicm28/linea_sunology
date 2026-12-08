"""Stub Windows minimal de resource pour les tests Home Assistant.

Ce module ne sert qu'à permettre l'import de homeassistant.runner sur Windows.
Les limites de descripteurs ne sont pas modifiées.
"""

from __future__ import annotations

RLIMIT_NOFILE = 8


def getrlimit(resource: int) -> tuple[int, int]:
    """Retourne une limite fictive suffisante pour les tests."""
    return (1024, 1024)


def setrlimit(resource: int, limits: tuple[int, int]) -> None:
    """N'applique aucune limite : les tests n'en ont pas besoin."""
    return None
