"""Kalenderentitet. Läser enbart förberäknad data."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import IbisCoordinator
from .entity import IbisEntity
from .models import AttrValue, Match
from .runtime import InnebandyConfigEntry
from .summaries import MATCH_DURATION, matches_in_range


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InnebandyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([InnebandyCalendar(entry.runtime_data.coordinator)])


def _to_calendar_event(match: Match) -> CalendarEvent | None:
    """Mappa en Match till ett CalendarEvent. None om tid saknas."""
    if match.dt is None:
        return None
    summary = match.title
    if match.is_live:
        summary = f"🔴 {summary}"
    if match.score_str:
        summary = f"{summary} ({match.score_str})"
    return CalendarEvent(
        start=match.dt,
        end=match.dt + MATCH_DURATION,
        summary=summary,
        description=match.competition,
        location=match.venue,
    )


class InnebandyCalendar(IbisEntity, CalendarEntity):
    """All filtrering/sortering sker i coordinatorn (via summaries.py)."""

    _attr_translation_key = "kalender"

    def __init__(self, coordinator: IbisCoordinator) -> None:
        super().__init__(coordinator, "calendar")

    @property
    def event(self) -> CalendarEvent | None:
        data = self.coordinator.data
        match = data.live_match or data.next_match
        return _to_calendar_event(match) if match else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        matches = matches_in_range(self.coordinator.data.matches, start_date, end_date)
        return [e for m in matches if (e := _to_calendar_event(m)) is not None]

    @property
    def extra_state_attributes(self) -> dict[str, AttrValue]:
        return self.coordinator.data.calendar_attributes
