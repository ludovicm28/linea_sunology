"""Configuration UI de LINEA Sunology : simulation ou lecture seule."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MODE,
    CONF_SCAN_INTERVAL,
    CONF_SIMULATION,
    CONF_SOURCES,
    DEFAULT_MODE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    MODE_READ_ONLY,
    MODE_SIMULATION,
    NAME,
    SOURCE_DOMAINS,
    SOURCE_KEYS,
)
from .core import RealModeNotAuthorized, resolve_mode
from .sources import discover_sources, invalid_source_keys


def _mode_schema(mode: str, scan_interval: int) -> vol.Schema:
    """Formulaire du mode et de l'intervalle."""
    return vol.Schema(
        {
            vol.Required(CONF_MODE, default=mode): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(
                            value=MODE_SIMULATION,
                            label="Simulation",
                        ),
                        selector.SelectOptionDict(
                            value=MODE_READ_ONLY,
                            label="Lecture seule",
                        ),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=scan_interval,
            ): vol.All(
                int,
                vol.Range(
                    min=MIN_SCAN_INTERVAL,
                    max=MAX_SCAN_INTERVAL,
                ),
            ),
        }
    )


def _sources_schema(defaults: dict) -> vol.Schema:
    """Formulaire des huit sources Sunology."""
    fields: dict = {}
    for key in SOURCE_KEYS:
        if defaults.get(key):
            marker = vol.Required(key, default=defaults[key])
        else:
            marker = vol.Required(key)
        fields[marker] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=SOURCE_DOMAINS[key])
        )
    return vol.Schema(fields)


def _current_interval(entry: ConfigEntry) -> int:
    """Retourne l'intervalle courant, borné."""
    raw = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = DEFAULT_SCAN_INTERVAL
    return max(MIN_SCAN_INTERVAL, min(MAX_SCAN_INTERVAL, value))


def _current_mode(entry: ConfigEntry) -> str:
    """Retourne le mode courant, avec repli sûr sur la simulation."""
    try:
        return resolve_mode(dict(entry.data), dict(entry.options))
    except RealModeNotAuthorized:
        return MODE_SIMULATION


class LineaSunologyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Crée une entrée en simulation ou en lecture seule."""

    VERSION = 1

    def __init__(self) -> None:
        self._pending: dict = {}

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> ConfigFlowResult:
        """Affiche le choix du mode."""
        if user_input is not None:
            if user_input[CONF_MODE] == MODE_READ_ONLY:
                self._pending = dict(user_input)
                return await self.async_step_sources()

            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=NAME,
                data={
                    **user_input,
                    CONF_SIMULATION: True,
                },
            )

        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_show_form(
            step_id="user",
            data_schema=_mode_schema(DEFAULT_MODE, DEFAULT_SCAN_INTERVAL),
        )

    async def async_step_sources(
        self,
        user_input: dict | None = None,
    ) -> ConfigFlowResult:
        """Demande les sources à lire en lecture seule."""
        errors: dict[str, str] = {}
        defaults = discover_sources(self.hass)

        if user_input is not None:
            defaults.update(user_input)
            sources = {key: user_input[key] for key in SOURCE_KEYS}
            if invalid_source_keys(self.hass, sources):
                errors["base"] = "invalid_source"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=NAME,
                    data={
                        **self._pending,
                        CONF_SIMULATION: False,
                        CONF_SOURCES: sources,
                    },
                )

        return self.async_show_form(
            step_id="sources",
            data_schema=_sources_schema(defaults),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Retourne le formulaire d'options."""
        return LineaSunologyOptionsFlow()


class LineaSunologyOptionsFlow(OptionsFlow):
    """Change le mode et l'intervalle d'une entrée existante."""

    def __init__(self) -> None:
        self._pending: dict = {}

    async def async_step_init(
        self,
        user_input: dict | None = None,
    ) -> ConfigFlowResult:
        """Affiche les options courantes."""
        entry = self.config_entry
        if user_input is not None:
            if user_input[CONF_MODE] == MODE_READ_ONLY:
                self._pending = dict(user_input)
                return await self.async_step_sources()

            data = {
                **user_input,
                CONF_SIMULATION: True,
            }
            existing_sources = entry.options.get(
                CONF_SOURCES,
                entry.data.get(CONF_SOURCES),
            )
            if existing_sources:
                data[CONF_SOURCES] = existing_sources
            return self.async_create_entry(title="", data=data)

        return self.async_show_form(
            step_id="init",
            data_schema=_mode_schema(
                _current_mode(entry),
                _current_interval(entry),
            ),
        )

    async def async_step_sources(
        self,
        user_input: dict | None = None,
    ) -> ConfigFlowResult:
        """Demande les sources en lecture seule, préremplies si possible."""
        entry = self.config_entry
        errors: dict[str, str] = {}
        existing = entry.options.get(
            CONF_SOURCES,
            entry.data.get(CONF_SOURCES, {}),
        )
        defaults = dict(existing) if isinstance(existing, dict) else {}
        for key, value in discover_sources(self.hass).items():
            defaults.setdefault(key, value)

        if user_input is not None:
            defaults.update(user_input)
            sources = {key: user_input[key] for key in SOURCE_KEYS}
            if invalid_source_keys(self.hass, sources):
                errors["base"] = "invalid_source"
            else:
                return self.async_create_entry(
                    title="",
                    data={
                        **self._pending,
                        CONF_SIMULATION: False,
                        CONF_SOURCES: sources,
                    },
                )

        return self.async_show_form(
            step_id="sources",
            data_schema=_sources_schema(defaults),
            errors=errors,
        )
