"""Tunn, typad API-klient för api.innebandy.se.

All parsing ligger i parsing.py och all beräkning i summaries.py –
den här klassen gör bara HTTP-anrop och returnerar parsade modeller.
"""
from __future__ import annotations

import logging
from typing import Any

import aiohttp

from .auth import IbisAuth
from .const import API_BASE, ObjectTypeId, SEARCH_URL
from .models import Match
from .parsing import parse_matches

_LOGGER = logging.getLogger(__name__)


class IbisApiError(Exception):
    """Fel vid anrop mot api.innebandy.se, med HTTP-statuskod."""

    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status
        self.body = body[:200]


class IbisApiClient:
    """HTTP-klient. Entity-klasser får aldrig anropa denna direkt –
    endast coordinatorn och config_flow (vid validering/sökning)."""

    def __init__(self, session: aiohttp.ClientSession, auth: IbisAuth) -> None:
        self._session = session
        self._auth = auth

    async def _get(self, url: str, *, params: dict[str, str] | None = None) -> Any:
        await self._auth.ensure_token()
        headers = self._auth.get_headers()
        async with self._session.get(url, headers=headers, params=params) as resp:
            if resp.status == 404:
                return None
            if not resp.ok:
                body = await resp.text()
                _LOGGER.debug("HTTP %d för %s", resp.status, url)
                raise IbisApiError(resp.status, body)
            return await resp.json()

    async def search_venues(self, name: str) -> list[dict[str, Any]]:
        return await self._search(name, ObjectTypeId.VENUE)

    async def search_teams(self, name: str) -> list[dict[str, Any]]:
        return await self._search(name, ObjectTypeId.TEAM)

    async def _search(self, name: str, object_type: ObjectTypeId) -> list[dict[str, Any]]:
        params = {"$filter": f"ObjectTypeID eq {object_type.value}"}
        data = await self._get(SEARCH_URL, params=params)
        if not isinstance(data, list):
            return []
        lower = name.lower()
        return [r for r in data if lower in (r.get("Name") or "").lower()]

    async def validate_venue(self, venue_id: int) -> str | None:
        data = await self._get(f"{API_BASE}/public/venues/{venue_id}")
        return data.get("Name") if data else None

    async def validate_team(self, season_id: int, team_id: int) -> str | None:
        data = await self._get(f"{API_BASE}/public/seasons/{season_id}/teams/{team_id}")
        return data.get("Name") if data else None

    async def get_venue_matches(self, season_id: int, venue_id: int) -> list[Match]:
        url = f"{API_BASE}/public/seasons/{season_id}/venues/{venue_id}/matches"
        return parse_matches(await self._get(url))

    async def get_team_matches(self, season_id: int, team_id: int) -> list[Match]:
        url = f"{API_BASE}/public/seasons/{season_id}/teams/{team_id}/matches"
        return parse_matches(await self._get(url))
