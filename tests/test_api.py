"""Tests for the Vezdehod HTTP client."""

from __future__ import annotations

import json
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

    async def text(self) -> str:
        if isinstance(self.data, str):
            return self.data
        return json.dumps(self.data)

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
@pytest.mark.parametrize(
    ("method_name", "response", "expected"),
    [
        ("async_send_sms", "sms sent", "sms sent"),
        ("async_confirm_sms", "valid sms", "valid sms"),
        ("async_check_auth", "success", "success"),
        ("async_check_auth", "", None),
    ],
)
async def test_auth_methods_accept_real_plain_text_responses(
    method_name: str,
    response: str,
    expected: str | None,
) -> None:
    session = FakeSession([FakeResponse(response)])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    method = getattr(client, method_name)
    result = (
        await method("0000") if method_name == "async_confirm_sms" else await method()
    )

    assert result == expected


@pytest.mark.asyncio
async def test_get_barriers_uses_verified_contract() -> None:
    session = FakeSession(
        [
            FakeResponse("success"),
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
            ),
        ]
    )
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    barriers = await client.async_get_barriers()

    assert [barrier.uid for barrier in barriers] == [7]
    check_method, check_url, check_kwargs = session.requests[0]
    assert check_method == "POST"
    assert check_url.endswith("/check_auth")
    assert check_kwargs["params"] == {
        "auth_phone": "79990000000",
        "mobile_key": "0123456789abcdef",
    }
    method, url, kwargs = session.requests[1]
    assert method == "GET"
    assert url.endswith("/get_facility")
    assert kwargs["params"] == {
        "auth_phone": "79990000000",
        "mobile_key": "0123456789abcdef",
    }


@pytest.mark.asyncio
async def test_get_barriers_detects_expired_session_before_facility_request() -> None:
    session = FakeSession([FakeResponse("Key Invalid")])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_get_barriers()

    assert len(session.requests) == 1
    assert session.requests[0][1].endswith("/check_auth")


@pytest.mark.asyncio
async def test_get_barriers_detects_plain_text_facility_auth_error() -> None:
    session = FakeSession(
        [
            FakeResponse("success"),
            FakeResponse("Unauthorized"),
        ]
    )
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_get_barriers()


@pytest.mark.asyncio
async def test_open_rejects_explicit_failure_message() -> None:
    session = FakeSession([FakeResponse({"message": "Access denied"})])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodCommandError):
        await client.async_open_barrier(7)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ("success", "success"),
        ("command sent", "command sent"),
        ("", "success"),
        ({"message": "success"}, "success"),
    ],
)
async def test_open_accepts_successful_http_response(
    response: Any,
    expected: str,
) -> None:
    session = FakeSession([FakeResponse(response)])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    assert await client.async_open_barrier(7) == expected


@pytest.mark.asyncio
async def test_auth_failure_message_is_not_accepted() -> None:
    session = FakeSession([FakeResponse({"message": "Auth failed"})])
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_check_auth()


@pytest.mark.asyncio
async def test_unauthorized_facility_message_is_not_accepted() -> None:
    session = FakeSession(
        [
            FakeResponse("success"),
            FakeResponse({"total": 0, "list": [], "message": "Unauthorized"}),
        ]
    )
    client = VezdehodClient(session, "79990000000", "0123456789abcdef")

    with pytest.raises(VezdehodAuthenticationError):
        await client.async_get_barriers()
