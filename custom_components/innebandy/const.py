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

CURRENT_SEASON_ID: Final = 44  # fallback om säsongen inte kan hämtas
SEASON_AUTO: Final = 0  # options-värde: hämta aktuell säsong från API:et
SEASONS_URL: Final = f"{API_BASE}/public/seasons"

POLL_INTERVAL_LIVE: Final = 30
POLL_INTERVAL_IDLE: Final = 900

CONF_TYPE: Final = "type"
CONF_OBJECT_ID: Final = "object_id"
CONF_OBJECT_NAME: Final = "object_name"
CONF_SEASON_ID: Final = "season_id"

# Plattformsnamn. Hålls som vanlig sträng (inte homeassistant.const.Platform)
# eftersom denna modul importeras av de HA-fria testbara modulerna.
PLATFORMS: Final[list[str]] = ["calendar", "sensor"]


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
    """MatchStatus enligt API-specen (IBIS v2, Match.MatchStatus)."""

    UNKNOWN = 0
    PLANNED = 1
    IN_PROGRESS = 2
    INTERMISSION = 3
    FINISHED = 4


LIVE_STATUSES: Final = frozenset({MatchStatus.IN_PROGRESS, MatchStatus.INTERMISSION})

EVENT_MATCH_EVENT: Final = f"{DOMAIN}_match_event"
EVENT_MATCH_CHANGED: Final = f"{DOMAIN}_match_changed"

CONF_PLAYERS: Final = "players"

# Långsam data (tabell, spelarstatistik) hämtas så här ofta, och dessutom
# direkt efter att en bevakad match blivit avslutad.
SLOW_REFRESH_INTERVAL: Final = 6 * 3600
# Snabbpolling börjar så här långt före avsparken (livematches listar en
# match 30 min före start) och pågår högst så här länge efter avsparken.
PRE_MATCH_WINDOW: Final = 30 * 60
MAX_MATCH_LENGTH: Final = 3 * 3600


class EventType(StrEnum):
    """Fältet "type" i eventet innebandy_match_event."""

    GOAL = "goal"
    ASSIST = "assist"
    PENALTY = "penalty"
    MATCH_STARTED = "match_started"
    PERIOD_ENDED = "period_ended"
    PERIOD_STARTED = "period_started"
    MATCH_ENDED = "match_ended"


class ChangeType(StrEnum):
    """Fältet "change" i eventet innebandy_match_changed."""

    TIME = "time"
    VENUE = "venue"
    CANCELLED = "cancelled"
    POSTPONED = "postponed"


class Outcome(StrEnum):
    """Utfall för det bevakade laget i en avslutad match."""

    WIN = "win"
    DRAW = "draw"
    LOSS = "loss"
