"""Tests for the Vezdehod HTTP client."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.vezdehod.api import (
    VezdehodAuthenticationError,
    VezdehodClient,
    VezdehodCommandError,
)


class FakeResponse:
    def __init__(self, data: Any, status: int = 200) -> None:
        self.data = data
        self.status = status

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        return None

    async def json(self, content_type=None):
        return self.data

    async def read(self) -> bytes:
        return b"image"

    def raise_for_status(self) -> None:
        return None


class FakeSession:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = responses
        self.requests: list[tuple[str, str, dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs):
        self.requests.append((method, url, kwargs))
        return self.responses.pop(0)

    def get(self, url: str, **kwargs):
        self.requests.append(("GET", url, kwargs))
        return self.responses.pop(0)


@pytest.mark.asyncio
async def test_get_barriers_uses_verified_contract() -> None:
    session = FakeSession(
        [
            FakeResponse(
                {
                    "total": 1,
                    "list": [
                        {
                            "uid": 7,
                            "home": "Дом",
                            "can_open": True,
                            "camera": "https://camera.example/image",
                        }
                    ],
                    "message": "success",
                }
            )
        ]
    )
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    barriers = await client.async_get_barriers()

    assert [barrier.uid for barrier in barriers] == [7]
    method, url, kwargs = session.requests[0]
    assert method == "GET"
    assert url.endswith("/get_facility")
    assert kwargs["params"] == {
        "auth_phone": "79990000000",
        "mobile_key": "0123456789abcdef",
    }


@pytest.mark.asyncio
async def test_open_rejects_non_success_message() -> None:
    session = FakeSession([FakeResponse({"message": "Access denied"})])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodCommandError):
        await client.async_open_barrier(7)


@pytest.mark.asyncio
async def test_auth_failure_message_is_not_accepted() -> None:
    session = FakeSession([FakeResponse({"message": "Auth failed"})])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_check_auth()


@pytest.mark.asyncio
async def test_unauthorized_facility_message_is_not_accepted() -> None:
    session = FakeSession(
        [FakeResponse({"total": 0, "list": [], "message": "Unauthorized"})]
    )
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_get_barriers()
