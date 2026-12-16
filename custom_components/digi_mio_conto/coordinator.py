from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import BASE_URL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


def parse_meta(html: str) -> dict[str, Any]:
    match = re.search(r"var\s+meta\s*=\s*(\{.*?\});", html, re.S)
    if not match:
        raise ValueError("La pagina Digi non contiene il blocco meta atteso")
    return json.loads(match.group(1))


def _parse_login_result(result: str) -> str:
    try:
        parsed = json.loads(result)
    except json.JSONDecodeError:
        return result
    return parsed if isinstance(parsed, str) else result


class DigiMioContoCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self._session: aiohttp.ClientSession | None = None
        super().__init__(
            hass,
            logger=_LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def async_shutdown(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _async_update_data(self) -> dict[str, Any]:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                cookie_jar=aiohttp.CookieJar(unsafe=False),
                timeout=aiohttp.ClientTimeout(total=30, connect=10),
            )
        try:
            async with self._session.get(f"{BASE_URL}/login") as response:
                _LOGGER.info("Digi login GET: HTTP %s", response.status)
                response.raise_for_status()
                await response.text()

            csrf_token = self._session.cookie_jar.filter_cookies(BASE_URL).get("csrf_token")
            csrf_value = csrf_token.value if csrf_token else ""
            payload = {
                "user": self.entry.data[CONF_USERNAME],
                "pass": self.entry.data[CONF_PASSWORD],
                "remember": "",
                "csrf_token": csrf_value,
            }
            async with self._session.post(f"{BASE_URL}/it/xhr-login", data=payload) as response:
                _LOGGER.info("Digi login POST: HTTP %s", response.status)
                response.raise_for_status()
                result = (await response.text()).strip()
            _LOGGER.info("Digi login response: %r", result[:200])
            if _parse_login_result(result) != "ok":
                raise UpdateFailed("Credenziali Digi non valide o CAPTCHA richiesto")

            async with self._session.get(f"{BASE_URL}/it/sim-info") as response:
                _LOGGER.info("Digi sim-info GET: HTTP %s", response.status)
                response.raise_for_status()
                html = await response.text()
            _LOGGER.info("Digi sim-info response: %d bytes", len(html))
            data = parse_meta(html)
            data["phone_number"] = _extract_phone_number(html)
            return data
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, json.JSONDecodeError) as err:
            _LOGGER.error("Aggiornamento Digi Mio Conto fallito: %s: %s", type(err).__name__, err)
            raise UpdateFailed(f"Impossibile aggiornare Digi Mio Conto: {err}") from err


def _extract_phone_number(html: str) -> str | None:
    match = re.search(
        r"Dettagli\s+per\s+il\s+numero.*?<strong[^>]*>\s*([0-9+ ]+)\s*</strong>",
        html,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1).strip() if match else None
