"""Sensorer: matcher, senaste resultat, tabell och spelare.

Läser enbart förberäknad data från coordinatorn (IbisData).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import Outcome
from .coordinator import IbisCoordinator
from .entity import IbisEntity
from .models import AttrValue, IbisData
from .runtime import InnebandyConfigEntry

LIVE_WITHOUT_SCORE: str = "live"


@dataclass(frozen=True, kw_only=True)
class IbisSensorEntityDescription(SensorEntityDescription):
    """Värde, attribut och bild – alla läses ur IbisData."""

    value_fn: Callable[[IbisData], datetime | str | None]
    attributes_fn: Callable[[IbisData], dict[str, AttrValue]]
    picture_fn: Callable[[IbisData], str | None] = lambda _: None
    team_only: bool = False


SENSORS: tuple[IbisSensorEntityDescription, ...] = (
    IbisSensorEntityDescription(
        key="next_match",
        translation_key="nasta_match",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda d: d.next_match.dt if d.next_match else None,
        attributes_fn=lambda d: d.next_attributes,
        picture_fn=lambda d: d.next_picture,
    ),
    IbisSensorEntityDescription(
        key="live_match",
        translation_key="live_match",
        value_fn=lambda d: (
            (d.live_match.score_str or LIVE_WITHOUT_SCORE) if d.live_match else None
        ),
        attributes_fn=lambda d: d.live_attributes,
        picture_fn=lambda d: d.live_picture,
    ),
    IbisSensorEntityDescription(
        key="last_result",
        translation_key="last_result",
        value_fn=lambda d: d.last_match.score_str if d.last_match else None,
        attributes_fn=lambda d: d.last_attributes,
        picture_fn=lambda d: d.last_picture,
    ),
    IbisSensorEntityDescription(
        key="last_outcome",
        translation_key="last_outcome",
        device_class=SensorDeviceClass.ENUM,
        options=[str(o) for o in Outcome],
        value_fn=lambda d: str(d.last_outcome) if d.last_outcome else None,
        attributes_fn=lambda d: {},
        team_only=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InnebandyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Tabellsensorer skapas för tävlingar som fanns vid start och
    spelarsensorer för spelarna i alternativen."""
    coordinator = entry.runtime_data.coordinator
    is_team = coordinator.team_id is not None
    entities: list[SensorEntity] = [
        IbisSensor(coordinator, desc)
        for desc in SENSORS
        if is_team or not desc.team_only
    ]
    entities += [
        IbisStandingsSensor(coordinator, cid, table.competition)
        for cid, table in coordinator.data.standings.items()
    ]
    entities += [
        IbisPlayerSensor(coordinator, pid, _player_name(coordinator.data, pid))
        for pid in sorted(coordinator.player_ids)
    ]
    async_add_entities(entities)


def _player_name(data: IbisData, player_id: int) -> str:
    stats = data.players.get(player_id)
    return stats.name if stats and stats.name else str(player_id)


class IbisSensor(IbisEntity, SensorEntity):
    """Sensor som läser ett värde ur coordinator.data."""

    entity_description: IbisSensorEntityDescription

    def __init__(
        self, coordinator: IbisCoordinator, description: IbisSensorEntityDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> datetime | str | None:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, AttrValue]:
        return self.entity_description.attributes_fn(self.coordinator.data)

    @property
    def entity_picture(self) -> str | None:
        return self.entity_description.picture_fn(self.coordinator.data)


class IbisStandingsSensor(IbisEntity, SensorEntity):
    """Lagets placering i en tävling. Hela tabellen som attribut."""

    _attr_translation_key = "standings"
    _unrecorded_attributes = frozenset({"table"})

    def __init__(
        self, coordinator: IbisCoordinator, competition_id: int, competition: str
    ) -> None:
        super().__init__(coordinator, f"standings_{competition_id}")
        self._competition_id = competition_id
        self._attr_translation_placeholders = {"competition": competition}

    @property
    def native_value(self) -> int | None:
        row = self.coordinator.data.own_rows.get(self._competition_id)
        return row.position if row else None

    @property
    def extra_state_attributes(self) -> dict[str, AttrValue]:
        return self.coordinator.data.standings_attributes.get(self._competition_id, {})


class IbisPlayerSensor(IbisEntity, SensorEntity):
    """Poäng för en spelare under säsongen, mål och assist som attribut."""

    _attr_translation_key = "player"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: IbisCoordinator, player_id: int, name: str) -> None:
        super().__init__(coordinator, f"player_{player_id}")
        self._player_id = player_id
        self._attr_translation_placeholders = {"player": name}

    @property
    def native_value(self) -> int | None:
        stats = self.coordinator.data.players.get(self._player_id)
        return stats.points if stats else None

    @property
    def extra_state_attributes(self) -> dict[str, AttrValue]:
        return self.coordinator.data.player_attributes.get(self._player_id, {})

    @property
    def entity_picture(self) -> str | None:
        stats = self.coordinator.data.players.get(self._player_id)
        return stats.image_url if stats else None
