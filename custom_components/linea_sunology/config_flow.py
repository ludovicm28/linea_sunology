"""Configuration UI de LINEA Sunology."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_SIMULATION,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)


class LineaSunologyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Crée une entrée en simulation uniquement."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> ConfigFlowResult:
        """Affiche le formulaire de création."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if not user_input.get(CONF_SIMULATION, True):
                errors["base"] = "simulation_required"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="LINEA Sunology",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SIMULATION, default=True): bool,
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=DEFAULT_SCAN_INTERVAL,
                    ): vol.All(
                        int,
                        vol.Range(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                        ),
                    ),
                }
            ),
            errors=errors,
        )
