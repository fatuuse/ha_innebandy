"""Innebandy-integration för Home Assistant. Tunn setup, ingen logik här."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import IbisApiClient
from .auth import IbisAuth
from .const import (
    CONF_OBJECT_ID,
    CONF_OBJECT_NAME,
    CONF_PLAYERS,
    CONF_SEASON_ID,
    CONF_TYPE,
    DOMAIN,
    PLATFORMS,
    SEASON_AUTO,
    ObjectType,
)
from .coordinator import IbisCoordinator
from .runtime import IbisRuntimeData, InnebandyConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: InnebandyConfigEntry) -> bool:
    try:
        object_type = ObjectType(entry.data[CONF_TYPE])
        object_id = int(entry.data[CONF_OBJECT_ID])
    except (KeyError, ValueError, TypeError) as err:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="invalid_entry_data"
        ) from err

    # Egen session per entry: handshake-cookien ska inte delas med andra
    # entries eller integrationer. Stängs via async_on_unload (även när
    # setup misslyckas och HA gör retry).
    session = async_create_clientsession(hass)
    entry.async_on_unload(session.close)

    client = IbisApiClient(session, IbisAuth(session))
    coordinator = IbisCoordinator(
        hass,
        entry,
        client,
        object_type=object_type,
        object_id=object_id,
        object_name=entry.data.get(CONF_OBJECT_NAME, str(object_id)),
        season_id=entry.options.get(CONF_SEASON_ID, SEASON_AUTO),
        players=frozenset(entry.options.get(CONF_PLAYERS, [])),
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = IbisRuntimeData(session=session, coordinator=coordinator)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: InnebandyConfigEntry
) -> None:
    """Ladda om när options (säsong) ändras."""
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: InnebandyConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: InnebandyConfigEntry) -> bool:
    """Stub: endast version 1 finns. Nyare versioner kan inte nedgraderas."""
    return entry.version == 1
