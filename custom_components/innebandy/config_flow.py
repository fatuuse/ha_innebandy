"""Config flow: välj typ → sök på namn → välj bland träffar.

Varje steg använder en egen, kortlivad aiohttp-session (egen cookiejar för
handshake) som stängs direkt efter anropet.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import IbisApiClient
from .auth import IbisAuth
from .const import (
    CONF_OBJECT_ID,
    CONF_OBJECT_NAME,
    CONF_PLAYERS,
    CONF_SEASON_ID,
    CONF_TYPE,
    CURRENT_SEASON_ID,
    DOMAIN,
    SEASON_AUTO,
    ObjectType,
)
from .exceptions import IbisApiError, IbisAuthError, IbisConnectionError
from .summaries import parse_player_ids

_LOGGER = logging.getLogger(__name__)

CONF_SEARCH_TEXT = "search_text"
CONF_CHOICE = "choice"


@asynccontextmanager
async def _client(hass: HomeAssistant) -> AsyncIterator[IbisApiClient]:
    """Signerad klient på en egen session som stängs efteråt."""
    session = async_create_clientsession(hass)
    try:
        yield IbisApiClient(session, IbisAuth(session))
    finally:
        await session.close()


class InnebandyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Tre steg: typ, sökning, val bland sökträffar."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> InnebandyOptionsFlow:
        return InnebandyOptionsFlow()

    def __init__(self) -> None:
        self._object_type: ObjectType = ObjectType.VENUE
        self._results: list[dict[str, Any]] = []

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Byt hall/lag utan att ta bort integrationen."""
        entry = self._get_reconfigure_entry()
        self._object_type = ObjectType(entry.data[CONF_TYPE])
        return await self.async_step_search()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._object_type = ObjectType(user_input[CONF_TYPE])
            return await self.async_step_search()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TYPE): SelectSelector(
                        SelectSelectorConfig(
                            options=[t.value for t in ObjectType],
                            translation_key="object_type",
                            mode=SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
        )

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            search_text = str(user_input.get(CONF_SEARCH_TEXT, "")).strip()
            if not search_text:
                errors[CONF_SEARCH_TEXT] = "empty_search"
            else:
                try:
                    async with _client(self.hass) as client:
                        if self._object_type is ObjectType.VENUE:
                            self._results = await client.search_venues(search_text)
                        else:
                            self._results = await client.search_teams(search_text)
                except IbisApiError as err:
                    _LOGGER.debug("Sökning misslyckades: HTTP %d", err.status)
                    errors["base"] = "search_failed"
                except (IbisConnectionError, IbisAuthError) as err:
                    _LOGGER.debug("Sökning misslyckades: %s", type(err).__name__)
                    errors["base"] = "cannot_connect"
                else:
                    _LOGGER.debug("Sökning gav %d träffar", len(self._results))
                    if not self._results:
                        errors[CONF_SEARCH_TEXT] = "no_results"
                    else:
                        return await self.async_step_pick()

        return self.async_show_form(
            step_id="search",
            data_schema=vol.Schema({vol.Required(CONF_SEARCH_TEXT): str}),
            errors=errors,
        )

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        choices = {
            str(r["ObjectID"]): str(r.get("Name") or r["ObjectID"])
            for r in self._results
            if r.get("ObjectID")
        }

        if user_input is not None:
            chosen = str(user_input[CONF_CHOICE])
            name = choices.get(chosen)
            if name is None or not chosen.isdigit():
                errors["base"] = "invalid_choice"
            else:
                chosen_id = int(chosen)
                unique_id = f"{self._object_type}_{chosen_id}"
                await self.async_set_unique_id(unique_id)
                if (
                    self.source != SOURCE_RECONFIGURE
                    or self._get_reconfigure_entry().unique_id != unique_id
                ):
                    self._abort_if_unique_id_configured()
                try:
                    async with _client(self.hass) as client:
                        if self._object_type is ObjectType.VENUE:
                            validated = await client.validate_venue(chosen_id)
                        else:
                            season = await client.get_current_season()
                            validated = await client.validate_team(
                                season or CURRENT_SEASON_ID, chosen_id
                            )
                except (IbisApiError, IbisConnectionError, IbisAuthError) as err:
                    _LOGGER.debug("Validering misslyckades: %s", type(err).__name__)
                    errors["base"] = "cannot_connect"
                else:
                    data = {
                        CONF_TYPE: self._object_type.value,
                        CONF_OBJECT_ID: chosen_id,
                        CONF_OBJECT_NAME: name,
                    }
                    if validated is None:
                        errors["base"] = "not_found"
                    elif self.source == SOURCE_RECONFIGURE:
                        return self.async_update_reload_and_abort(
                            self._get_reconfigure_entry(),
                            unique_id=unique_id,
                            title=name,
                            data=data,
                        )
                    else:
                        return self.async_create_entry(title=name, data=data)

        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema({vol.Required(CONF_CHOICE): vol.In(choices)}),
            errors=errors,
        )


class InnebandyOptionsFlow(OptionsFlow):
    """Alternativ: säsong och (för lag) spelare att följa. Laddar om entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        is_team = self.config_entry.data.get(CONF_TYPE) == ObjectType.TEAM
        errors: dict[str, str] = {}
        options = self.config_entry.options
        players_text = " ".join(str(p) for p in options.get(CONF_PLAYERS, []))

        if user_input is not None:
            data: dict[str, Any] = {CONF_SEASON_ID: user_input[CONF_SEASON_ID]}
            if is_team:
                players_text = str(user_input.get(CONF_PLAYERS, ""))
                players = parse_player_ids(players_text)
                if players is None:
                    errors[CONF_PLAYERS] = "invalid_players"
                else:
                    data[CONF_PLAYERS] = players
            if not errors:
                return self.async_create_entry(data=data)

        schema: dict[Any, Any] = {
            vol.Required(
                CONF_SEASON_ID, default=options.get(CONF_SEASON_ID, SEASON_AUTO)
            ): vol.All(vol.Coerce(int), vol.Range(min=SEASON_AUTO)),
        }
        if is_team:
            schema[vol.Optional(CONF_PLAYERS, default=players_text)] = str
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(schema), errors=errors
        )
