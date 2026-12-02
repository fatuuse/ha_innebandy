"""Kalenderentitet. Läser enbart förberäknad data – gör ingen logik själv."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IbisCoordinator
from .models import Match
from .runtime import InnebandyConfigEntry
from .summaries import MATCH_DURATION, matches_in_range


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InnebandyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([InnebandyCalendar(entry.runtime_data.coordinator, entry)])


def _to_calendar_event(match: Match) -> CalendarEvent:
    """Mappa en Match till ett CalendarEvent. Ren representation, ingen beräkning."""
    summary = match.title
    if match.is_live:
        summary = f"🔴 {summary}"
    if match.score_str:
        summary = f"{summary} ({match.score_str})"
    assert match.dt is not None
    return CalendarEvent(
        start=match.dt,
        end=match.dt + MATCH_DURATION,
        summary=summary,
        description=match.competition,
        location=match.venue,
    )


class InnebandyCalendar(CoordinatorEntity[IbisCoordinator], CalendarEntity):
    """All filtrering/sortering sker i coordinatorn (via summaries.py)."""

    _attr_has_entity_name = True
    _attr_translation_key = "kalender"

    def __init__(self, coordinator: IbisCoordinator, entry: InnebandyConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calendar"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.object_name,
            manufacturer="Innebandy",
        )

    @property
    def event(self) -> CalendarEvent | None:
        data = self.coordinator.data
        match = data.live_match or data.next_match
        if match is None or match.dt is None:
            return None
        return _to_calendar_event(match)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        matches = matches_in_range(self.coordinator.data.matches, start_date, end_date)
        return [_to_calendar_event(m) for m in matches]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        live, nxt = data.live_match, data.next_match
        return {
            "live_match": live.title if live else None,
            "live_score": live.score_str if live else None,
            "next_match": nxt.title if nxt else None,
            "next_match_time": nxt.dt.isoformat() if nxt and nxt.dt else None,
            "next_venue": nxt.venue if nxt else None,
            "next_competition": nxt.competition if nxt else None,
            "upcoming_count": data.upcoming_count,
        }
