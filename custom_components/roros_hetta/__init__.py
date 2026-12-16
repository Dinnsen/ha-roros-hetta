"""Røros Hetta / Safera cooker hood over Bluetooth."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from .bluez_pairing import BluezPairingError, async_bluez_disconnect
from .const import CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES, DOMAIN
from .device import SaferaHoodDevice
from .protocol import advertised_pairing_mode

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.FAN,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass
class RorosHettaData:
    """Runtime data for a config entry."""

    device: SaferaHoodDevice
    cancel_resume: CALLBACK_TYPE | None = field(default=None)


type RorosHettaConfigEntry = ConfigEntry[RorosHettaData]


async def async_setup_entry(hass: HomeAssistant, entry: RorosHettaConfigEntry) -> bool:
    """Set up the hood from a config entry."""
    address: str = entry.unique_id or entry.data["address"]
    ble_device = bluetooth.async_ble_device_from_address(hass, address, connectable=True)
    if ble_device is None:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="not_found",
            translation_placeholders={"address": address},
        )

    device = SaferaHoodDevice(ble_device, entry.title)
    entry.runtime_data = RorosHettaData(device=device)

    @callback
    def _async_update_ble(
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        device.set_ble_device(service_info.device, service_info.rssi)
        device.update_pairing_mode(
            advertised_pairing_mode(
                getattr(service_info, "raw", None), service_info.manufacturer_data
            )
        )

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            _async_update_ble,
            bluetooth.BluetoothCallbackMatcher(address=address, connectable=True),
            bluetooth.BluetoothScanningMode.PASSIVE,
        )
    )

    device.start(
        lambda coro: entry.async_create_background_task(
            hass, coro, f"{DOMAIN} connection {address}"
        )
    )

    async def _async_stop(_event: Event) -> None:
        await device.stop(keep_link=True)

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    info_applied = False

    @callback
    def _async_update_device_info() -> None:
        """Copy model/serial/firmware into the device registry once read."""
        nonlocal info_applied
        if info_applied or not device.info:
            return
        info_applied = True
        registry = dr.async_get(hass)
        for dev in dr.async_entries_for_config_entry(registry, entry.entry_id):
            if (DOMAIN, device.address) not in dev.identifiers:
                continue
            info = device.info
            registry.async_update_device(
                dev.id,
                model=info.get("model") or dev.model,
                serial_number=info.get("serial_number") or dev.serial_number,
                sw_version=info.get("firmware") or info.get("software") or dev.sw_version,
                hw_version=info.get("hardware") or dev.hw_version,
            )

    entry.async_on_unload(device.add_listener(_async_update_device_info))

    issue_id = f"press_ok_{entry.entry_id}"
    issue_open = False

    @callback
    def _async_check_lost(_now=None) -> None:
        """Ask to press the OK button when a paired hood is out of reach."""
        nonlocal issue_open
        if device.lost and not issue_open:
            issue_open = True
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="press_ok",
                translation_placeholders={"name": entry.title},
            )
        elif not device.lost and issue_open:
            issue_open = False
            ir.async_delete_issue(hass, DOMAIN, issue_id)

    entry.async_on_unload(device.add_listener(_async_check_lost))
    entry.async_on_unload(async_track_time_interval(hass, _async_check_lost, timedelta(seconds=30)))
    entry.async_on_unload(lambda: ir.async_delete_issue(hass, DOMAIN, issue_id))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RorosHettaConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = entry.runtime_data
        if data.cancel_resume:
            data.cancel_resume()
        # A reload takes the connection over again; a removal closes it below.
        await data.device.stop(keep_link=entry.disabled_by is None)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: RorosHettaConfigEntry) -> None:
    """Close a connection kept open for a reload when the hood is removed."""
    address: str = entry.unique_id or entry.data["address"]
    try:
        await async_bluez_disconnect(address)
    except (BluezPairingError, OSError, EOFError) as err:
        _LOGGER.debug("Could not close the connection to %s: %s", address, err)


async def async_pause_connection(hass: HomeAssistant, entry: RorosHettaConfigEntry) -> None:
    """Release the Bluetooth connection for a while so the phone app can connect."""
    data = entry.runtime_data
    minutes = entry.options.get(CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES)
    if data.cancel_resume:
        data.cancel_resume()
        data.cancel_resume = None
    await data.device.pause()
    if minutes > 0:

        @callback
        def _resume(_now) -> None:
            data.cancel_resume = None
            data.device.resume()

        data.cancel_resume = async_call_later(hass, minutes * 60, _resume)


@callback
def async_resume_connection(entry: RorosHettaConfigEntry) -> None:
    """Take the Bluetooth connection back."""
    data = entry.runtime_data
    if data.cancel_resume:
        data.cancel_resume()
        data.cancel_resume = None
    data.device.resume()
