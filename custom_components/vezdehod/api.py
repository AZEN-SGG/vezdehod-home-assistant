"""Asynchronous client for the Vezdehod HTTP API."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout

from .const import API_BASE_URL, API_TIMEOUT_SECONDS
from .models import Barrier


class VezdehodError(Exception):
    """Base error for the Vezdehod client."""


class VezdehodConnectionError(VezdehodError):
    """The service could not be reached or returned an invalid response."""


class VezdehodAuthenticationError(VezdehodError):
    """The service rejected the registered phone and device key."""


class VezdehodCommandError(VezdehodError):
    """A command was accepted over HTTP but rejected by the service."""


class VezdehodClient:
    """Small async client matching the Android 2.5.3 API contract."""

    def __init__(
        self,
        session: ClientSession,
        phone: str,
        mobile_key: str,
        *,
        base_url: str = API_BASE_URL,
    ) -> None:
        self._session = session
        self.phone = phone
        self.mobile_key = mobile_key
        self._base_url = base_url.rstrip("/") + "/"
        self._timeout = ClientTimeout(total=API_TIMEOUT_SECONDS)

    async def async_send_sms(self) -> str | None:
        """Ask the service to send an authorization SMS."""
        data = await self._request_data(
            "POST",
            "auth",
            params=self._auth_params,
            accept_text=True,
        )
        self._raise_if_rejected(data, authentication=True)
        return _message(data)

    async def async_confirm_sms(self, sms_code: str) -> str | None:
        """Register this integration device key with an SMS code."""
        data = await self._request_data(
            "POST",
            "auth",
            params={**self._auth_params, "sms_code": sms_code},
            accept_text=True,
        )
        self._raise_if_rejected(data, authentication=True)
        return _message(data)

    async def async_check_auth(self) -> str | None:
        """Check whether the phone/device-key pair is still authorized."""
        data = await self._request_data(
            "POST",
            "check_auth",
            params=self._auth_params,
            accept_text=True,
        )
        self._raise_if_rejected(data, authentication=True)
        return _message(data)

    async def async_get_barriers(self) -> list[Barrier]:
        """Return access-control points visible to the account."""
        # The facility endpoint does not reliably signal an expired session.
        # Verify the device key first so the coordinator can start HA reauth.
        await self.async_check_auth()
        data = await self._request_data(
            "GET",
            "get_facility",
            params=self._auth_params,
            accept_text=True,
        )
        self._raise_if_rejected(data, authentication=True)
        if not isinstance(data, Mapping):
            raise VezdehodConnectionError("Facility response is not an object")

        raw_list = data.get("list")
        if raw_list is None and data.get("total") in (0, "0"):
            return []
        if not isinstance(raw_list, list):
            raise VezdehodConnectionError("Facility response has no list")

        barriers: list[Barrier] = []
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            try:
                barriers.append(Barrier.from_dict(item))
            except ValueError:
                continue
        return barriers

    async def async_open_barrier(self, uid: int) -> str:
        """Send a momentary open command to one access-control point."""
        data = await self._request_data(
            "POST",
            "open",
            params={**self._auth_params, "uid": str(uid)},
            accept_text=True,
        )
        self._raise_if_rejected(data, authentication=False)
        message = _message(data)
        return message or "success"

    async def async_get_camera_image(self, url: str) -> bytes:
        """Fetch the current image from a dynamic camera URL."""
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise VezdehodConnectionError("Camera URL is invalid")
        try:
            async with self._session.get(url, timeout=self._timeout) as response:
                if response.status in {401, 403}:
                    raise VezdehodAuthenticationError("Camera access was rejected")
                response.raise_for_status()
                return await response.read()
        except VezdehodError:
            raise
        except (ClientError, TimeoutError) as err:
            raise VezdehodConnectionError("Unable to fetch camera image") from err

    @property
    def _auth_params(self) -> dict[str, str]:
        return {
            "auth_phone": self.phone,
            "mobile_key": self.mobile_key,
        }

    async def _request_data(
        self,
        method: str,
        endpoint: str,
        *,
        params: Mapping[str, str],
        accept_text: bool = False,
    ) -> Any:
        try:
            async with self._session.request(
                method,
                self._base_url + endpoint,
                params=params,
                timeout=self._timeout,
            ) as response:
                await self._raise_for_http_status(response)
                body = await response.text()
                try:
                    return json.loads(body)
                except (TypeError, ValueError) as err:
                    text = body.strip()
                    if accept_text:
                        return text
                    raise VezdehodConnectionError(
                        "The service returned invalid JSON"
                    ) from err
        except VezdehodError:
            raise
        except (ClientError, TimeoutError) as err:
            raise VezdehodConnectionError("Unable to reach Vezdehod") from err

    @staticmethod
    async def _raise_for_http_status(response: ClientResponse) -> None:
        if response.status in {401, 403}:
            raise VezdehodAuthenticationError("Authorization was rejected")
        try:
            response.raise_for_status()
        except ClientError as err:
            raise VezdehodConnectionError(
                f"Vezdehod returned HTTP {response.status}"
            ) from err

    @staticmethod
    def _raise_if_rejected(data: Any, *, authentication: bool) -> None:
        message = _message(data)
        if not message:
            return
        normalized = message.casefold()
        rejection_markers = (
            "denied",
            "error",
            "failed",
            "forbidden",
            "invalid",
            "not authorized",
            "not found",
            "expired",
            "unauthorized",
        )
        if not any(marker in normalized for marker in rejection_markers):
            return
        if authentication:
            raise VezdehodAuthenticationError(message)
        raise VezdehodCommandError(message)


def _message(data: Any) -> str | None:
    if isinstance(data, str):
        message = data.strip()
        return message or None
    if not isinstance(data, Mapping):
        return None
    value = data.get("message")
    if value is None:
        return None
    message = str(value).strip()
    return message or None
