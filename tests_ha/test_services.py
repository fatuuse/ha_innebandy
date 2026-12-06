"""Tjänsten innebandy.refresh."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.innebandy.const import (
    CONF_OBJECT_ID,
    CONF_OBJECT_NAME,
    CONF_TYPE,
    DOMAIN,
)


def _entry(hass: HomeAssistant, object_type: str, object_id: int) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"{object_type}_{object_id}",
        title=f"Test {object_type}",
        data={
            CONF_TYPE: object_type,
            CONF_OBJECT_ID: object_id,
            CONF_OBJECT_NAME: f"Test {object_type}",
        },
    )
    entry.add_to_hass(hass)
    return entry


async def test_refresh_alla_poster(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    venue = _entry(hass, "venue", 222222)
    team = _entry(hass, "team", 111111)
    # Första async_setup startar integrationen, och HA laddar då alla poster.
    assert await hass.config_entries.async_setup(venue.entry_id)
    await hass.async_block_till_done()
    assert team.state is ConfigEntryState.LOADED
    venue_calls = mock_api["get_venue_matches"].await_count
    team_calls = mock_api["get_team_matches"].await_count

    await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)

    assert mock_api["get_venue_matches"].await_count == venue_calls + 1
    assert mock_api["get_team_matches"].await_count == team_calls + 1


async def test_refresh_en_post_med_tabell(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    team = _entry(hass, "team", 111111)
    assert await hass.config_entries.async_setup(team.entry_id)
    await hass.async_block_till_done()
    standings_calls = mock_api["get_standings"].await_count

    await hass.services.async_call(
        DOMAIN,
        "refresh",
        {"config_entry_id": team.entry_id, "include_standings": True},
        blocking=True,
    )

    assert mock_api["get_standings"].await_count > standings_calls


async def test_refresh_okand_post_ger_fel(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    venue = _entry(hass, "venue", 222222)
    assert await hass.config_entries.async_setup(venue.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "refresh", {"config_entry_id": "finns_inte"}, blocking=True
        )
    assert err.value.translation_key == "entry_not_found"
