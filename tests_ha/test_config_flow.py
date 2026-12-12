"""Config flow, options flow och reconfigure."""

from __future__ import annotations

from unittest.mock import AsyncMock

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.innebandy.const import (
    CONF_EVENTS,
    CONF_LIVE_INTERVAL,
    CONF_OBJECT_ID,
    CONF_OBJECT_NAME,
    CONF_PLAYERS,
    CONF_SEASON_ID,
    CONF_TYPE,
    DOMAIN,
)
from custom_components.innebandy.exceptions import IbisConnectionError


async def _to_pick(hass: HomeAssistant, object_type: str = "venue") -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TYPE: object_type}
    )
    assert result["step_id"] == "search"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"search_text": "Test"}
    )
    assert result["step_id"] == "pick"
    return result["flow_id"]


async def test_skapar_entry_for_hall(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    flow_id = await _to_pick(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"choice": "222222"}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Testhallen"
    assert result["data"] == {
        CONF_TYPE: "venue",
        CONF_OBJECT_ID: 222222,
        CONF_OBJECT_NAME: "Testhallen",
    }


async def test_natverksfel_visar_cannot_connect(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    mock_api["search_venues"].side_effect = IbisConnectionError("timeout")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TYPE: "venue"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"search_text": "Test"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_inga_traffar(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    mock_api["search_venues"].return_value = []
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TYPE: "venue"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"search_text": "Test"}
    )

    assert result["errors"] == {"search_text": "no_results"}


async def test_redan_konfigurerad(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="venue_222222").add_to_hass(hass)
    flow_id = await _to_pick(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"choice": "222222"}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_byter_hall(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="venue_333333",
        data={CONF_TYPE: "venue", CONF_OBJECT_ID: 333333, CONF_OBJECT_NAME: "Gamla"},
    )
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "search"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"search_text": "Test"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"choice": "222222"}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_OBJECT_ID] == 222222
    assert entry.unique_id == "venue_222222"


async def test_options_sasong(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="venue_222222",
        data={CONF_TYPE: "venue", CONF_OBJECT_ID: 222222, CONF_OBJECT_NAME: "Hall"},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SEASON_ID: 45}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # Hallar har bara säsong i alternativen (hämtas en gång per dygn).
    assert entry.options == {CONF_SEASON_ID: 45}


async def test_options_spelare_for_lag(
    hass: HomeAssistant, mock_api: dict[str, AsyncMock]
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="team_111111",
        data={CONF_TYPE: "team", CONF_OBJECT_ID: 111111, CONF_OBJECT_NAME: "Lag"},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SEASON_ID: 0,
            CONF_LIVE_INTERVAL: "60",
            CONF_EVENTS: True,
            CONF_PLAYERS: "abc",
        },
    )
    assert result["errors"] == {CONF_PLAYERS: "invalid_players"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SEASON_ID: 0,
            CONF_LIVE_INTERVAL: "60",
            CONF_EVENTS: True,
            CONF_PLAYERS: "333333, 444444",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_PLAYERS] == [333333, 444444]
    assert entry.options[CONF_LIVE_INTERVAL] == 60
    assert entry.options[CONF_EVENTS] is True
