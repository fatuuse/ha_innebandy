"""Filter så att samma händelse bara skickas en gång på eventbussen.

Bevakar flera poster samma match (t.ex. ett lag och hallen det spelar i,
eller två lag som möter varandra) ser alla samma mål och samma slutsignal.
Filtret delas mellan posterna. Inga homeassistant-importer, testbart.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Hashable
from typing import Final

from .models import IbisEvent, MatchChange

# Så länge en skickad händelse kommer ihåg (sekunder).
DEDUPE_TTL: Final = 6 * 3600


def event_key(event: IbisEvent) -> tuple[Hashable, ...]:
    """Mål/assist/utvisning per händelse-ID, statusbyten per match och typ."""
    return ("event", str(event.type), event.match_id, event.event_id, event.player)


def change_key(change: MatchChange) -> tuple[Hashable, ...]:
    return ("change", str(change.change), change.match_id, change.new)


class EventDeduplicator:
    """Kommer ihåg skickade händelser i DEDUPE_TTL sekunder."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._seen: dict[tuple[Hashable, ...], float] = {}

    def first_time(self, key: tuple[Hashable, ...]) -> bool:
        """True första gången nyckeln ses (inom DEDUPE_TTL)."""
        now = self._clock()
        self._seen = {k: t for k, t in self._seen.items() if now - t < DEDUPE_TTL}
        if key in self._seen:
            return False
        self._seen[key] = now
        return True
