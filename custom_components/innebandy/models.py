"""Rena datamodeller – inga aiohttp- eller homeassistant-importer.

Detta gör modellerna (och all logik som bara jobbar med dem) testbara
utan nätverk och utan en körande Home Assistant-instans.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .const import MatchStatus


@dataclass(frozen=True, slots=True)
class Match:
    """En match, parsad från API:ets råa JSON."""

    match_id: int
    status: MatchStatus
    dt: datetime | None
    home_team: str
    away_team: str
    home_score: int | None
    away_score: int | None
    has_final: bool
    cancelled: bool
    postponed: bool
    time_missing: bool
    venue: str
    competition: str
    season_id: int
    broadcast_url: str | None

    @property
    def is_live(self) -> bool:
        return self.status is MatchStatus.LIVE

    @property
    def is_finished(self) -> bool:
        return self.status is MatchStatus.FINISHED

    @property
    def is_upcoming(self) -> bool:
        """Matchen är inte avslutad, inställd eller flyttad."""
        return not self.is_finished and not self.cancelled and not self.postponed

    @property
    def score_str(self) -> str | None:
        if self.home_score is not None and self.away_score is not None:
            return f"{self.home_score} – {self.away_score}"
        return None

    @property
    def title(self) -> str:
        return f"{self.home_team} – {self.away_team}"


@dataclass(frozen=True, slots=True)
class IbisData:
    """Förberäknad data från coordinatorn.

    Entities ska bara läsa fälten här – ingen filtrering, sortering
    eller tidsjämförelse i entity-properties.
    """

    matches: tuple[Match, ...]
    live_match: Match | None
    next_match: Match | None
    upcoming_count: int
