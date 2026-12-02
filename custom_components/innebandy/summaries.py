"""Ren affärslogik – ingen aiohttp/homeassistant-import, helt testbar.

Coordinatorn anropar build_ibis_data() en gång per uppdatering. Entities
gör ingen egen filtrering/sortering/tidsjämförelse, de läser bara
resultatet (IbisData).
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .models import IbisData, Match

MATCH_DURATION = timedelta(hours=2)


def find_live_match(matches: list[Match]) -> Match | None:
    """Första matchen med status LIVE, om någon."""
    return next((m for m in matches if m.is_live), None)


def find_upcoming(matches: list[Match], now: datetime) -> list[Match]:
    """Kommande matcher (ej avslutade/inställda/flyttade), tidssorterade."""
    upcoming = [m for m in matches if m.is_upcoming and m.dt is not None and m.dt > now]
    return sorted(upcoming, key=lambda m: m.dt)  # type: ignore[arg-type,return-value]


def build_ibis_data(matches: list[Match], now: datetime) -> IbisData:
    """Beräkna live-match, nästa match och antal kommande – en gång."""
    upcoming = find_upcoming(matches, now)
    return IbisData(
        matches=tuple(matches),
        live_match=find_live_match(matches),
        next_match=upcoming[0] if upcoming else None,
        upcoming_count=len(upcoming),
    )


def matches_in_range(
    matches: tuple[Match, ...], start: datetime, end: datetime
) -> list[Match]:
    """Matcher vars tidsintervall [dt, dt+2h] överlappar [start, end].

    Inställda matcher utelämnas; matcher utan känd tid kan inte placeras
    i kalendern och utelämnas också.
    """
    result: list[Match] = []
    for match in matches:
        if match.dt is None or match.cancelled:
            continue
        match_end = match.dt + MATCH_DURATION
        if match.dt > end or match_end < start:
            continue
        result.append(match)
    return result
