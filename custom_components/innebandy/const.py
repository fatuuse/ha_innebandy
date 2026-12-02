"""Konstanter för Innebandy-integrationen.

OBS: Denna modul får inte importera från aiohttp eller homeassistant –
den är en beroende för de rena, testbara modulerna models.py och
summaries.py (och transitivt parsing.py).
"""
from __future__ import annotations

from enum import IntEnum, StrEnum
from typing import Final

DOMAIN: Final = "innebandy"

API_BASE: Final = "https://api.innebandy.se/v2/api"
STARTKIT_URL: Final = f"{API_BASE}/auth/startkit"
HANDSHAKE_URL: Final = f"{API_BASE}/auth/handshake"
SEARCH_URL: Final = f"{API_BASE}/public/search"

TOKEN_EXPIRY_BUFFER: Final = 120  # sekunder

CURRENT_SEASON_ID: Final = 44

POLL_INTERVAL_LIVE: Final = 30
POLL_INTERVAL_IDLE: Final = 900

CONF_TYPE: Final = "type"
CONF_OBJECT_ID: Final = "object_id"
CONF_OBJECT_NAME: Final = "object_name"

# Plattformsnamn. Hålls som vanlig sträng (inte homeassistant.const.Platform)
# eftersom denna modul importeras av de HA-fria testbara modulerna.
PLATFORMS: Final[list[str]] = ["calendar"]


class ObjectType(StrEnum):
    """Vad en config entry pekar på."""

    VENUE = "venue"
    TEAM = "team"


class ObjectTypeId(IntEnum):
    """ObjectTypeID enligt /public/search – bekräftat från API-svar."""

    TEAM = 1
    VENUE = 8
    PERSON = 47


class MatchStatus(IntEnum):
    """MatchStatus enligt API:et."""

    UNKNOWN = 0
    PLANNED = 1
    LIVE = 3
    FINISHED = 4
