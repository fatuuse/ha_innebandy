"""Tester för parse_match/parse_matches – ren parsing, ingen nätverksåtkomst."""
from __future__ import annotations

from custom_components.innebandy.const import MatchStatus
from custom_components.innebandy.parsing import parse_match, parse_matches

RAW_MATCH = {
    "MatchID": 1703992,
    "MatchStatus": 1,
    "MatchDateTime": "2027-02-20T16:30:00",
    "HomeTeam": "Ingarö IF (B)",
    "AwayTeam": "Åkersberga IBF (B)",
    "GoalsHomeTeam": None,
    "GoalsAwayTeam": None,
    "HasFinalResult": False,
    "Cancelled": False,
    "Postponed": False,
    "MatchTimeMissing": False,
    "Venue": "Ingarö Sporthall ",
    "CompetitionName": "Herrar Division 4 Norra",
    "SeasonID": 44,
    "BroadcastUrl": "",
}


def test_parse_match_basic_fields() -> None:
    match = parse_match(RAW_MATCH)
    assert match.match_id == 1703992
    assert match.status is MatchStatus.PLANNED
    assert match.home_team == "Ingarö IF (B)"
    assert match.venue == "Ingarö Sporthall"  # trimmad
    assert match.broadcast_url is None  # tom sträng -> None
    assert match.score_str is None


def test_parse_match_handles_missing_datetime() -> None:
    raw = dict(RAW_MATCH, MatchDateTime="0001-01-01T00:00:00")
    assert parse_match(raw).dt is None


def test_parse_match_handles_empty_datetime() -> None:
    raw = dict(RAW_MATCH, MatchDateTime="")
    assert parse_match(raw).dt is None


def test_parse_match_handles_unknown_status() -> None:
    raw = dict(RAW_MATCH, MatchStatus=99)
    assert parse_match(raw).status is MatchStatus.UNKNOWN


def test_parse_match_with_live_score() -> None:
    raw = dict(RAW_MATCH, MatchStatus=3, GoalsHomeTeam=2, GoalsAwayTeam=1)
    match = parse_match(raw)
    assert match.is_live
    assert match.score_str == "2 – 1"


def test_parse_match_finished_is_not_upcoming() -> None:
    raw = dict(RAW_MATCH, MatchStatus=4, HasFinalResult=True)
    match = parse_match(raw)
    assert match.is_finished
    assert not match.is_upcoming


def test_parse_matches_ignores_non_list_input() -> None:
    assert parse_matches(None) == []
    assert parse_matches({"error": "not found"}) == []


def test_parse_matches_parses_each_item() -> None:
    result = parse_matches([RAW_MATCH, RAW_MATCH])
    assert len(result) == 2
    assert all(m.match_id == 1703992 for m in result)
