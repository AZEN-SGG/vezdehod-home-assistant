"""Shared Vezdehod entity implementation."""

from __future__ import annotations

from hashlib import sha256

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import VezdehodCoordinator
from .models import Barrier


class VezdehodEntity(CoordinatorEntity[VezdehodCoordinator]):
    """Base entity backed by one barrier from the coordinator."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: VezdehodCoordinator,
        barrier: Barrier,
        phone: str,
    ) -> None:
        super().__init__(coordinator)
        self._barrier_uid = barrier.uid
        account = sha256(phone.encode()).hexdigest()[:12]
        self._entity_prefix = f"{account}_{barrier.uid}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._entity_prefix)},
            manufacturer="Комендант 24",
            model="Вездеход КПУ",
            name=barrier.title,
        )

    @property
    def barrier(self) -> Barrier:
        """Return the latest barrier object."""
        return self.coordinator.data.get(
            self._barrier_uid,
            Barrier(
                uid=self._barrier_uid,
                home="",
                description="",
                state="",
                can_open=False,
                can_create_guest=False,
                can_use_ble=False,
                camera_url=None,
                open_url=None,
                guest_order_num=None,
                longitude=None,
                latitude=None,
            ),
        )

    @property
    def available(self) -> bool:
        """Return whether the barrier is still present."""
        return super().available and self._barrier_uid in self.coordinator.data
