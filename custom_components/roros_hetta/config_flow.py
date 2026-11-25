"""Config flow for Røros Hetta (Safera)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig, NumberSelectorMode

from . import RorosHettaConfigEntry
from .const import CONF_PAUSE_MINUTES, DEFAULT_NAME, DEFAULT_PAUSE_MINUTES, DOMAIN
from .protocol import SERVICE_UUID


def _is_safera(info: BluetoothServiceInfoBleak) -> bool:
    return SERVICE_UUID in (uuid.lower() for uuid in info.service_uuids)


def _title(info: BluetoothServiceInfoBleak) -> str:
    if info.name and info.name.replace(":", "").upper() != info.address.replace(":", "").upper():
        return info.name
    return f"{DEFAULT_NAME} {info.address[-5:]}"


class RorosHettaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise."""
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._discovered: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a device found by Bluetooth discovery."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery = discovery_info
        self.context["title_placeholders"] = {"name": _title(discovery_info)}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm discovery."""
        assert self._discovery is not None
        if user_input is not None:
            return self._create(self._discovery, user_input.get(CONF_NAME))
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={
                "name": _title(self._discovery),
                "address": self._discovery.address,
            },
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick a discovered hood."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self._create(self._discovered[address], user_input.get(CONF_NAME))

        current = self._async_current_ids(include_ignore=False)
        for info in async_discovered_service_info(self.hass, connectable=True):
            if info.address in current or info.address in self._discovered:
                continue
            if _is_safera(info):
                self._discovered[info.address] = info

        if not self._discovered:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(
                        {
                            addr: f"{_title(info)} ({addr})"
                            for addr, info in self._discovered.items()
                        }
                    ),
                    vol.Optional(CONF_NAME): str,
                }
            ),
        )

    @callback
    def _create(self, info: BluetoothServiceInfoBleak, name: str | None) -> ConfigFlowResult:
        return self.async_create_entry(
            title=name or _title(info),
            data={CONF_ADDRESS: info.address},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: RorosHettaConfigEntry) -> RorosHettaOptionsFlow:
        """Options."""
        return RorosHettaOptionsFlow()


class RorosHettaOptionsFlow(OptionsFlow):
    """Options: how long the connection is released for the phone app."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage options."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_PAUSE_MINUTES: int(user_input[CONF_PAUSE_MINUTES])}
            )
        current = self.config_entry.options.get(CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PAUSE_MINUTES, default=current): NumberSelector(
                        NumberSelectorConfig(
                            min=0,
                            max=240,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    )
                }
            ),
        )
