"""Config flow for Vezdehod."""

from __future__ import annotations

import secrets
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    VezdehodAuthenticationError,
    VezdehodClient,
    VezdehodConnectionError,
)
from .const import CONF_MOBILE_KEY, CONF_PHONE, DOMAIN

CONF_SMS_CODE = "sms_code"
MIN_PHONE_LENGTH = 10
MAX_PHONE_LENGTH = 15
RUSSIAN_PHONE_LENGTH = 11


class VezdehodConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure Vezdehod with the service's SMS registration flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._pending: dict[str, str] = {}

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Collect a phone number and request an SMS."""
        errors: dict[str, str] = {}
        if user_input is not None:
            phone = _normalize_phone(user_input[CONF_PHONE])
            if not MIN_PHONE_LENGTH <= len(phone) <= MAX_PHONE_LENGTH:
                errors["base"] = "invalid_phone"
            else:
                await self.async_set_unique_id(phone)
                self._abort_if_unique_id_configured()
                mobile_key = secrets.token_hex(8)
                client = self._client(phone, mobile_key)
                try:
                    await client.async_send_sms()
                except VezdehodAuthenticationError:
                    errors["base"] = "invalid_auth"
                except VezdehodConnectionError:
                    errors["base"] = "cannot_connect"
                else:
                    self._pending = {
                        CONF_PHONE: phone,
                        CONF_MOBILE_KEY: mobile_key,
                    }
                    return await self.async_step_confirm()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PHONE, default="+7"): TextSelector(
                        TextSelectorConfig(
                            type=TextSelectorType.TEL,
                            autocomplete="tel",
                        )
                    )
                },
            ),
            errors=errors,
        )

    async def async_step_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Confirm the new device key using the received SMS code."""
        if not self._pending:
            return self.async_abort(reason="missing_registration")

        errors: dict[str, str] = {}
        if user_input is not None:
            sms_code = str(user_input[CONF_SMS_CODE]).strip()
            client = self._client(
                self._pending[CONF_PHONE],
                self._pending[CONF_MOBILE_KEY],
            )
            try:
                await client.async_confirm_sms(sms_code)
                await client.async_check_auth()
                await client.async_get_barriers()
            except VezdehodAuthenticationError:
                errors["base"] = "invalid_auth"
            except VezdehodConnectionError:
                errors["base"] = "cannot_connect"
            else:
                phone = self._pending[CONF_PHONE]
                return self.async_create_entry(
                    title=_format_phone(phone),
                    data=self._pending,
                )

        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_SMS_CODE): str},
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: dict[str, Any],
    ) -> ConfigFlowResult:
        """Start reauthorizing an existing device key."""
        self._pending = {
            CONF_PHONE: entry_data[CONF_PHONE],
            CONF_MOBILE_KEY: entry_data[CONF_MOBILE_KEY],
        }
        try:
            await self._client(
                self._pending[CONF_PHONE],
                self._pending[CONF_MOBILE_KEY],
            ).async_send_sms()
        except VezdehodAuthenticationError:
            return self.async_abort(reason="invalid_auth")
        except VezdehodConnectionError:
            return self.async_abort(reason="cannot_connect")
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Finish reauthorization using an SMS code."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = self._client(
                self._pending[CONF_PHONE],
                self._pending[CONF_MOBILE_KEY],
            )
            try:
                await client.async_confirm_sms(str(user_input[CONF_SMS_CODE]).strip())
                await client.async_check_auth()
            except VezdehodAuthenticationError:
                errors["base"] = "invalid_auth"
            except VezdehodConnectionError:
                errors["base"] = "cannot_connect"
            else:
                entry = self.hass.config_entries.async_get_entry(
                    self.context["entry_id"]
                )
                if entry is None:
                    return self.async_abort(reason="unknown")
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates=self._pending,
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_SMS_CODE): str},
            ),
            errors=errors,
        )

    def _client(self, phone: str, mobile_key: str) -> VezdehodClient:
        return VezdehodClient(
            async_get_clientsession(self.hass),
            phone,
            mobile_key,
        )


def _normalize_phone(value: Any) -> str:
    return "".join(character for character in str(value) if character.isdigit())


def _format_phone(phone: str) -> str:
    if len(phone) == RUSSIAN_PHONE_LENGTH and phone.startswith(("7", "8")):
        return f"+7 {phone[1:4]} {phone[4:7]}-{phone[7:9]}-{phone[9:11]}"
    return f"+{phone}"
