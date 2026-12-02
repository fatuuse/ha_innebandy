"""DataUpdateCoordinator – enda plats där API-anrop och beräkning sker."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import IbisApiClient, IbisApiError
from .const import (
    CURRENT_SEASON_ID,
    DOMAIN,
    POLL_INTERVAL_IDLE,
    POLL_INTERVAL_LIVE,
    ObjectType,
)
from .models import IbisData
from .summaries import build_ibis_data

_LOGGER = logging.getLogger(__name__)


class IbisCoordinator(DataUpdateCoordinator[IbisData]):
    """Hämtar matcher och förbereder all data entities behöver.

    Entity-klasser får aldrig anropa IbisApiClient själva – all I/O och
    all filtrering/sortering sker här (eller i summaries.py).
    """

    def __init__(
        self,
        hass: HomeAssistant,
        client: IbisApiClient,
        object_type: ObjectType,
        object_id: int,
        object_name: str,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=POLL_INTERVAL_IDLE),
        )
        self._client = client
        self._object_type = object_type
        self._object_id = object_id
        self.object_name = object_name
        self._not_found_issue_id = f"object_not_found_{object_type}_{object_id}"

    async def _async_update_data(self) -> IbisData:
        try:
            if self._object_type is ObjectType.VENUE:
                matches = await self._client.get_venue_matches(
                    CURRENT_SEASON_ID, self._object_id
                )
            else:
                matches = await self._client.get_team_matches(
                    CURRENT_SEASON_ID, self._object_id
                )
        except IbisApiError as err:
            if err.status == 404:
                self._create_not_found_issue()
            raise UpdateFailed(f"API-fel ({err.status})") from err

        ir.async_delete_issue(self.hass, DOMAIN, self._not_found_issue_id)

        data = build_ibis_data(matches, dt_util.utcnow())
        self.update_interval = timedelta(
            seconds=POLL_INTERVAL_LIVE if data.live_match else POLL_INTERVAL_IDLE
        )
        return data

    def _create_not_found_issue(self) -> None:
        """Skapa en Repairs-issue om det konfigurerade objektet inte hittas.

        Detta kräver användaråtgärd (ta bort och lägg till på nytt) – därför
        Repairs istället för ett tyst fel eller bara en loggrad.
        """
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._not_found_issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="object_not_found",
            translation_placeholders={"name": self.object_name},
        )
