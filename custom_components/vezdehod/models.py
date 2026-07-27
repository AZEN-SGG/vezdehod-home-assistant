"""Data models returned by Vezdehod."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return False


def _as_optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class Barrier:
    """One access-control point returned by the service."""

    uid: int
    home: str
    description: str
    state: str
    can_open: bool
    can_create_guest: bool
    can_use_ble: bool
    camera_url: str | None
    open_url: str | None
    guest_order_num: str | None
    longitude: float | None
    latitude: float | None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Barrier:
        """Create a barrier from an API object."""
        uid = data.get("uid")
        if isinstance(uid, bool):
            raise ValueError("Barrier uid must be an integer")
        try:
            parsed_uid = int(uid)
        except (TypeError, ValueError) as err:
            raise ValueError("Barrier uid is missing or invalid") from err

        home = str(data.get("home") or "").strip()
        description = str(data.get("description") or "").strip()
        return cls(
            uid=parsed_uid,
            home=home,
            description=description,
            state=str(data.get("state") or "").strip(),
            can_open=_as_bool(data.get("can_open")),
            can_create_guest=_as_bool(data.get("can_create_guest")),
            can_use_ble=_as_bool(data.get("can_use_ble")),
            camera_url=_as_optional_url(data.get("camera")),
            open_url=_as_optional_url(data.get("open_url")),
            guest_order_num=_as_optional_string(data.get("guest_order_num")),
            longitude=_as_optional_float(data.get("lon")),
            latitude=_as_optional_float(data.get("lat")),
        )

    @property
    def title(self) -> str:
        """Return a stable human-readable title."""
        return self.home or self.description or f"КПУ {self.uid}"


def _as_optional_string(value: Any) -> str | None:
    if value is None:
        return None
    parsed = str(value).strip()
    return parsed or None


def _as_optional_url(value: Any) -> str | None:
    return _as_optional_string(value)
