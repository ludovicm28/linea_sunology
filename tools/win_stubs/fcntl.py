"""Stub Windows minimal de fcntl pour les tests Home Assistant.

Ce module ne sert qu'à permettre l'import de homeassistant.runner sur Windows.
Il n'est jamais utilisé en production : LINEA tourne sous Linux. Les verrous de
fichier ne sont pas nécessaires aux tests d'intégration en mémoire.
"""

from __future__ import annotations

LOCK_EX = 2
LOCK_NB = 4
LOCK_SH = 1
LOCK_UN = 8


def flock(fd: int, operation: int) -> None:
    """Ne verrouille rien : suffisant pour les tests sans accès concurrent."""
    return None


def fcntl(fd: int, cmd: int, arg: int = 0) -> int:
    """Retourne zéro pour les appels non utilisés par les tests."""
    return 0
