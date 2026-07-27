"""Open buttons for Vezdehod access-control points."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import VezdehodError
from .const import CONF_PHONE
from .coordinator import VezdehodCoordinator
from .entity import VezdehodEntity
from .models import Barrier


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one open button per access-control point."""
    runtime = entry.runtime_data
    async_add_entities(
        VezdehodOpenButton(runtime.coordinator, barrier, entry.data[CONF_PHONE])
        for barrier in runtime.coordinator.data.values()
    )


class VezdehodOpenButton(VezdehodEntity, ButtonEntity):
    """Momentary button that sends the gate-open command."""

    _attr_icon = "mdi:gate-open"
    _attr_translation_key = "open"

    def __init__(
        self,
        coordinator: VezdehodCoordinator,
        barrier: Barrier,
        phone: str,
    ) -> None:
        super().__init__(coordinator, barrier, phone)
        self._attr_unique_id = f"{self._entity_prefix}_open"

    @property
    def available(self) -> bool:
        """Only allow commands the account is currently permitted to send."""
        return super().available and self.barrier.can_open

    async def async_press(self) -> None:
        """Open the access-control point."""
        try:
            await self.coordinator.client.async_open_barrier(self._barrier_uid)
        except VezdehodError as err:
            raise HomeAssistantError(
                translation_domain="vezdehod",
                translation_key="open_failed",
            ) from err
