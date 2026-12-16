"""Diagnostics: raw and decoded data, to verify the decoding on new hoods."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from . import RorosHettaConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: RorosHettaConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    device = entry.runtime_data.device
    live = device.live
    decoded: dict[str, Any] | None = None
    if live is not None:
        decoded = {k: v for k, v in asdict(live).items() if k != "raw"}
        decoded["active_errors"] = live.active_errors
        decoded["motor_auto"] = live.motor_auto
        decoded["light_auto"] = live.light_auto

    return {
        "options": dict(entry.options),
        "connected": device.connected,
        "paused": device.paused,
        "last_error": device.last_error,
        "link_taken_over": device.link_taken_over,
        "last_update": device.last_update.isoformat() if device.last_update else None,
        "rssi": device.rssi,
        "device_info": device.info,
        "config": {
            "length": len(device.config.raw),
            "motor_speed_count": device.config.motor_speed_count,
            "light_step_count": device.config.light_step_count,
            "hex": device.config.raw.hex(),
        },
        "live": {
            "length": len(live.raw) if live else None,
            "hex": live.raw.hex() if live else None,
            "decoded": decoded,
        },
        "last_unparsed_hex": device.last_unparsed.hex() if device.last_unparsed else None,
        "needs_pairing": device.needs_pairing,
        "bluez": await device.async_bluez_state(),
    }
