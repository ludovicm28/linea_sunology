"""Configuration pytest commune aux tests LINEA Sunology."""

from __future__ import annotations

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Active la découverte du dossier custom_components pour chaque test."""
    yield
