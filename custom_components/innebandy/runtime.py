"""Runtime-data lagrad på ConfigEntry.runtime_data (inte hass.data)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

import aiohttp
from homeassistant.config_entries import ConfigEntry

from .coordinator import IbisCoordinator


@dataclass
class IbisRuntimeData:
    """Allt en config entry behöver under körning."""

    session: aiohttp.ClientSession
    coordinator: IbisCoordinator


InnebandyConfigEntry: TypeAlias = ConfigEntry[IbisRuntimeData]
