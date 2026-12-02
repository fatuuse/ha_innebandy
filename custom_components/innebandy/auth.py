"""Autentisering mot api.innebandy.se."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

import aiohttp

from .const import HANDSHAKE_URL, STARTKIT_URL, TOKEN_EXPIRY_BUFFER

_LOGGER = logging.getLogger(__name__)


class IbisAuth:
    """Hanterar startkit + handshake och token-förnyelse."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._token: str | None = None
        self._expires_at: datetime | None = None

    async def ensure_token(self) -> str:
        """Returnera ett giltigt token; hämta nytt vid behov."""
        if (
            self._token
            and self._expires_at
            and datetime.utcnow() < self._expires_at - timedelta(seconds=TOKEN_EXPIRY_BUFFER)
        ):
            return self._token
        await self._refresh()
        assert self._token is not None
        return self._token

    async def _refresh(self) -> None:
        async with self._session.get(STARTKIT_URL) as resp:
            if not resp.ok:
                body = await resp.text()
                raise RuntimeError(f"startkit HTTP {resp.status}: {body[:200]}")
            data = await resp.json()

        self._token = data["accessToken"]
        self._expires_at = datetime.utcnow() + timedelta(minutes=28)

        # Best-effort – stats.innebandy.se fortsätter fungera utan handshake
        # för de endpoints vi använder, men vi gör samma anrop som webbklienten.
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            async with self._session.post(
                HANDSHAKE_URL, headers=headers, data=aiohttp.FormData()
            ) as resp:
                _LOGGER.debug("handshake HTTP %d", resp.status)
        except aiohttp.ClientError as err:
            _LOGGER.debug("handshake misslyckades (ignoreras): %s", err)

    def get_headers(self) -> dict[str, str]:
        if not self._token:
            return {}
        return {"Authorization": f"Bearer {self._token}"}
