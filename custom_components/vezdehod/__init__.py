"""Home Assistant integration for Vezdehod."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import VezdehodClient
from .const import CONF_MOBILE_KEY, CONF_PHONE
from .coordinator import VezdehodCoordinator

PLATFORMS = [Platform.BUTTON, Platform.CAMERA]


@dataclass(slots=True)
class VezdehodRuntimeData:
    """Objects shared by Vezdehod platforms."""

    client: VezdehodClient
    coordinator: VezdehodCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Vezdehod from a config entry."""
    client = VezdehodClient(
        async_get_clientsession(hass),
        entry.data[CONF_PHONE],
        entry.data[CONF_MOBILE_KEY],
    )
    coordinator = VezdehodCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = VezdehodRuntimeData(client, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Vezdehod config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
