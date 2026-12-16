from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any

import voluptuous as vol
from aiohttp import ClientError
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN
from .coordinator import DigiMioContoCoordinator

_LOGGER = logging.getLogger(__name__)


class DigiMioContoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            _LOGGER.info("Avvio configurazione Digi Mio Conto")
            entry = SimpleNamespace(data=user_input)
            coordinator = DigiMioContoCoordinator(self.hass, entry)
            try:
                await coordinator._async_update_data()
            except (ClientError, OSError, UpdateFailed, ValueError) as err:
                _LOGGER.error(
                    "Configurazione Digi Mio Conto fallita: %s: %s",
                    type(err).__name__,
                    err,
                )
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(user_input[CONF_USERNAME])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Digi Mio Conto", data=user_input)
            finally:
                await coordinator.async_shutdown()

        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): vol.All(str, vol.Length(min=1)),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
