"""Diagnostics for Vezdehod."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_MOBILE_KEY, CONF_PHONE

TO_REDACT = {
    CONF_MOBILE_KEY,
    CONF_PHONE,
    "camera_url",
    "open_url",
    "guest_order_num",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> dict[str, Any]:
    """Return redacted integration diagnostics."""
    coordinator = entry.runtime_data.coordinator
    barriers = [
        {
            "uid": barrier.uid,
            "home": barrier.home,
            "description": barrier.description,
            "state": barrier.state,
            "can_open": barrier.can_open,
            "can_create_guest": barrier.can_create_guest,
            "camera_url": barrier.camera_url,
            "open_url": barrier.open_url,
            "guest_order_num": barrier.guest_order_num,
        }
        for barrier in coordinator.data.values()
    ]
    return async_redact_data(
        {
            "entry": dict(entry.data),
            "coordinator_success": coordinator.last_update_success,
            "barriers": barriers,
        },
        TO_REDACT,
    )
