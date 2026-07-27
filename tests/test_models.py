"""Tests for Vezdehod response models."""

import pytest

from custom_components.vezdehod.models import Barrier


def test_barrier_from_api_response() -> None:
    payload = {
        "uid": 42,
        "home": "Паркинг",
        "description": "Въезд",
        "state": "active",
        "can_open": True,
        "can_create_guest": 1,
        "can_use_ble": "false",
        "camera": "https://camera.example/snapshot",
        "open_url": "",
        "guest_order_num": "123",
        "lon": "37.61",
        "lat": 55.75,
    }
    barrier = Barrier.from_dict(payload)

    assert barrier.uid == int(payload["uid"])
    assert barrier.title == "Паркинг"
    assert barrier.can_open is True
    assert barrier.can_create_guest is True
    assert barrier.can_use_ble is False
    assert barrier.camera_url == "https://camera.example/snapshot"
    assert barrier.open_url is None
    assert barrier.longitude == float(payload["lon"])


def test_barrier_requires_numeric_uid() -> None:
    with pytest.raises(ValueError, match="uid"):
        Barrier.from_dict({"uid": None})
