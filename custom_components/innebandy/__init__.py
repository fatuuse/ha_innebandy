"""Innebandy-integration för Home Assistant. Tunn setup, ingen logik här."""
from __future__ import annotations

import aiohttp
from homeassistant.core import HomeAssistant

from .api import IbisApiClient
from .auth import IbisAuth
from .const import CONF_OBJECT_ID, CONF_OBJECT_NAME, CONF_TYPE, PLATFORMS, ObjectType
from .coordinator import IbisCoordinator
from .runtime import IbisRuntimeData, InnebandyConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: InnebandyConfigEntry) -> bool:
    session = aiohttp.ClientSession()
    client = IbisApiClient(session, IbisAuth(session))

    coordinator = IbisCoordinator(
        hass,
        client,
        object_type=ObjectType(entry.data[CONF_TYPE]),
        object_id=entry.data[CONF_OBJECT_ID],
        object_name=entry.data[CONF_OBJECT_NAME],
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = IbisRuntimeData(session=session, coordinator=coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: InnebandyConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.session.close()
    return unload_ok
