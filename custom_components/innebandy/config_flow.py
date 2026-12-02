"""Config flow: välj typ → sök på namn → välj bland träffar."""
from __future__ import annotations

import logging

import aiohttp
import voluptuous as vol
from homeassistant import config_entries

from .api import IbisApiClient, IbisApiError
from .auth import IbisAuth
from .const import (
    CONF_OBJECT_ID,
    CONF_OBJECT_NAME,
    CONF_TYPE,
    CURRENT_SEASON_ID,
    DOMAIN,
    ObjectType,
)

_LOGGER = logging.getLogger(__name__)


async def _build_client() -> tuple[aiohttp.ClientSession, IbisApiClient]:
    session = aiohttp.ClientSession()
    return session, IbisApiClient(session, IbisAuth(session))


class InnebandyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Tre steg: typ, sökning, val bland sökträffar."""

    VERSION = 1

    def __init__(self) -> None:
        self._object_type: ObjectType | None = None
        self._results: list[dict[str, str | int]] = []

    async def async_step_user(
        self, user_input: dict[str, str] | None = None
    ) -> config_entries.ConfigFlowResult:
        if user_input is not None:
            self._object_type = ObjectType(user_input[CONF_TYPE])
            return await self.async_step_search()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TYPE): vol.In(
                        {ObjectType.VENUE: "Hall", ObjectType.TEAM: "Lag"}
                    )
                }
            ),
        )

    async def async_step_search(
        self, user_input: dict[str, str] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            search_text = user_input.get("search_text", "").strip()
            if not search_text:
                errors["search_text"] = "empty_search"
            else:
                session, client = await _build_client()
                try:
                    if self._object_type is ObjectType.VENUE:
                        self._results = await client.search_venues(search_text)
                    else:
                        self._results = await client.search_teams(search_text)
                except IbisApiError as err:
                    _LOGGER.debug("Sökning misslyckades HTTP %d", err.status)
                    errors["base"] = "search_failed"
                finally:
                    await session.close()

                if not errors and not self._results:
                    errors["search_text"] = "no_results"
                if not errors:
                    return await self.async_step_pick()

        return self.async_show_form(
            step_id="search",
            data_schema=vol.Schema({vol.Required("search_text"): str}),
            errors=errors,
        )

    async def async_step_pick(
        self, user_input: dict[str, str] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        choices = {
            str(r["ObjectID"]): str(r.get("Name", r["ObjectID"]))
            for r in self._results
            if r.get("ObjectID")
        }

        if user_input is not None:
            chosen_id = int(user_input["choice"])
            name = choices.get(str(chosen_id))
            if name is None:
                errors["base"] = "invalid_choice"
            else:
                session, client = await _build_client()
                try:
                    if self._object_type is ObjectType.VENUE:
                        validated = await client.validate_venue(chosen_id)
                    else:
                        validated = await client.validate_team(
                            CURRENT_SEASON_ID, chosen_id
                        )
                except IbisApiError as err:
                    _LOGGER.debug("Validering misslyckades HTTP %d", err.status)
                    validated = None
                finally:
                    await session.close()

                if validated is None:
                    errors["base"] = "cannot_connect"
                else:
                    assert self._object_type is not None
                    await self.async_set_unique_id(f"{self._object_type}_{chosen_id}")
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_TYPE: self._object_type,
                            CONF_OBJECT_ID: chosen_id,
                            CONF_OBJECT_NAME: name,
                        },
                    )

        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema({vol.Required("choice"): vol.In(choices)}),
            errors=errors,
        )
