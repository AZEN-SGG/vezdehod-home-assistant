"""Data coordinator for the Vezdehod integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import (
    VezdehodAuthenticationError,
    VezdehodClient,
    VezdehodConnectionError,
)
from .const import COORDINATOR_UPDATE_INTERVAL, DOMAIN
from .models import Barrier

_LOGGER = logging.getLogger(__name__)


class VezdehodCoordinator(DataUpdateCoordinator[dict[int, Barrier]]):
    """Refresh the current facility list and its dynamic URLs."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: VezdehodClient,
    ) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"{DOMAIN}-{entry.entry_id}",
            update_interval=COORDINATOR_UPDATE_INTERVAL,
            config_entry=entry,
        )
        self.client = client

    async def _async_update_data(self) -> dict[int, Barrier]:
        try:
            barriers = await self.client.async_get_barriers()
        except VezdehodAuthenticationError as err:
            raise ConfigEntryAuthFailed from err
        except VezdehodConnectionError as err:
            raise UpdateFailed(str(err)) from err
        return {barrier.uid: barrier for barrier in barriers}
