"""Snapshot cameras for Vezdehod access-control points."""

from __future__ import annotations

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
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
    """Set up cameras for barriers that expose a snapshot URL."""
    runtime = entry.runtime_data
    async_add_entities(
        VezdehodCamera(runtime.coordinator, barrier, entry.data[CONF_PHONE])
        for barrier in runtime.coordinator.data.values()
        if barrier.camera_url
    )


class VezdehodCamera(VezdehodEntity, Camera):
    """Camera that fetches the current snapshot on demand."""

    _attr_icon = "mdi:cctv"
    _attr_translation_key = "gate"

    def __init__(
        self,
        coordinator: VezdehodCoordinator,
        barrier: Barrier,
        phone: str,
    ) -> None:
        super().__init__(coordinator, barrier, phone)
        # CoordinatorEntity does not continue cooperative initialization to Camera.
        Camera.__init__(self)
        self._attr_unique_id = f"{self._entity_prefix}_camera"

    async def async_camera_image(
        self,
        width: int | None = None,
        height: int | None = None,
    ) -> bytes | None:
        """Return the latest camera image."""
        if not self.barrier.camera_url:
            return None
        try:
            return await self.coordinator.client.async_get_camera_image(
                self.barrier.camera_url
            )
        except VezdehodError:
            return None
