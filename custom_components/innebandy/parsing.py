"""Ren parsing av API:ets JSON till Match. Inga aiohttp/HA-importer.

Separerad från api.py så att den kan testas utan nätverksbibliotek.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from .const import CURRENT_SEASON_ID, MatchStatus
from .models import Match


def parse_match(raw: dict[str, Any]) -> Match:
    """Parsa ett rått match-objekt från api.innebandy.se."""
    dt = _parse_datetime(raw.get("MatchDateTime", ""))

    try:
        status = MatchStatus(raw.get("MatchStatus", 0))
    except ValueError:
        status = MatchStatus.UNKNOWN

    return Match(
        match_id=raw.get("MatchID", 0),
        status=status,
        dt=dt,
        home_team=raw.get("HomeTeam", ""),
        away_team=raw.get("AwayTeam", ""),
        home_score=raw.get("GoalsHomeTeam"),
        away_score=raw.get("GoalsAwayTeam"),
        has_final=bool(raw.get("HasFinalResult")),
        cancelled=bool(raw.get("Cancelled")),
        postponed=bool(raw.get("Postponed")),
        time_missing=bool(raw.get("MatchTimeMissing")),
        venue=(raw.get("Venue") or "").strip(),
        competition=raw.get("CompetitionName", ""),
        season_id=raw.get("SeasonID", CURRENT_SEASON_ID),
        broadcast_url=raw.get("BroadcastUrl") or None,
    )


def parse_matches(raw_list: Any) -> list[Match]:
    """Parsa en lista av matcher. Returnerar tom lista på oväntad form."""
    if not isinstance(raw_list, list):
        return []
    return [parse_match(m) for m in raw_list]


def _parse_datetime(dt_str: str) -> datetime | None:
    """API:et skickar '0001-01-01T00:00:00' när tid saknas."""
    if not dt_str or dt_str.startswith("0001"):
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
