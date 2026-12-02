"""Tester för live/nästa-match-beräkning i summaries.py.

Ren logik, inga HA- eller nätverksberoenden – detta är den kod som
tidigare låg i entity-properties och flyttades hit för att bli testbar.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from custom_components.innebandy.const import MatchStatus
from custom_components.innebandy.models import Match
from custom_components.innebandy.summaries import (
    build_ibis_data,
    find_live_match,
    find_upcoming,
    matches_in_range,
)

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def _match(**overrides: Any) -> Match:
    base: dict[str, Any] = {
        "match_id": 1,
        "status": MatchStatus.PLANNED,
        "dt": NOW + timedelta(days=1),
        "home_team": "Ingarö",
        "away_team": "Nacka",
        "home_score": None,
        "away_score": None,
        "has_final": False,
        "cancelled": False,
        "postponed": False,
        "time_missing": False,
        "venue": "Ingarö Sporthall",
        "competition": "Div 4",
        "season_id": 44,
        "broadcast_url": None,
    }
    base.update(overrides)
    return Match(**base)


def test_find_live_match_returns_the_live_one() -> None:
    matches = [
        _match(match_id=1, status=MatchStatus.PLANNED),
        _match(match_id=2, status=MatchStatus.LIVE),
    ]
    live = find_live_match(matches)
    assert live is not None
    assert live.match_id == 2


def test_find_live_match_none_when_no_live() -> None:
    matches = [_match(status=MatchStatus.PLANNED), _match(status=MatchStatus.FINISHED)]
    assert find_live_match(matches) is None


def test_find_upcoming_excludes_past_finished_cancelled_postponed() -> None:
    matches = [
        _match(match_id=1, dt=NOW - timedelta(days=1)),  # redan passerad
        _match(match_id=2, dt=NOW + timedelta(days=1)),  # ska vara med
        _match(match_id=3, status=MatchStatus.FINISHED, dt=NOW + timedelta(days=2)),
        _match(match_id=4, cancelled=True, dt=NOW + timedelta(days=3)),
        _match(match_id=5, postponed=True, dt=NOW + timedelta(days=4)),
    ]
    upcoming = find_upcoming(matches, NOW)
    assert [m.match_id for m in upcoming] == [2]


def test_find_upcoming_sorted_by_time() -> None:
    matches = [
        _match(match_id=1, dt=NOW + timedelta(days=3)),
        _match(match_id=2, dt=NOW + timedelta(days=1)),
    ]
    upcoming = find_upcoming(matches, NOW)
    assert [m.match_id for m in upcoming] == [2, 1]


def test_find_upcoming_ignores_matches_without_time() -> None:
    matches = [_match(match_id=1, dt=None)]
    assert find_upcoming(matches, NOW) == []


def test_build_ibis_data_combines_live_and_next() -> None:
    matches = [
        _match(match_id=1, status=MatchStatus.LIVE, dt=NOW),
        _match(match_id=2, dt=NOW + timedelta(days=1)),
    ]
    data = build_ibis_data(matches, NOW)
    assert data.live_match is not None
    assert data.live_match.match_id == 1
    assert data.next_match is not None
    assert data.next_match.match_id == 2
    assert data.upcoming_count == 1


def test_build_ibis_data_empty_input() -> None:
    data = build_ibis_data([], NOW)
    assert data.live_match is None
    assert data.next_match is None
    assert data.upcoming_count == 0


def test_matches_in_range_filters_by_overlap() -> None:
    matches = (
        _match(match_id=1, dt=NOW),
        _match(match_id=2, dt=NOW + timedelta(days=10)),
    )
    result = matches_in_range(matches, NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    assert [m.match_id for m in result] == [1]


def test_matches_in_range_skips_cancelled() -> None:
    matches = (_match(match_id=1, dt=NOW, cancelled=True),)
    result = matches_in_range(matches, NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    assert result == []


def test_matches_in_range_skips_matches_without_time() -> None:
    matches = (_match(match_id=1, dt=None),)
    result = matches_in_range(matches, NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    assert result == []
