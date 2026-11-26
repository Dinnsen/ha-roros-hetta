"""Switches: automatic fan, automatic light and the Bluetooth connection."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry, async_pause_connection, async_resume_connection
from .entity import RorosHettaEntity
from .protocol import Command, LiveData

# One command at a time per entity.
PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class AutoSwitchDescription(SwitchEntityDescription):
    """Describes an auto mode switch."""

    command: Command
    value_fn: Callable[[LiveData], bool]


AUTO_SWITCHES = (
    AutoSwitchDescription(
        key="motor_auto",
        translation_key="motor_auto",
        command=Command.SET_HOOD_MOTOR_AUTO_MODE,
        value_fn=lambda d: d.motor_auto,
    ),
    AutoSwitchDescription(
        key="light_auto",
        translation_key="light_auto",
        command=Command.SET_HOOD_LIGHT_AUTO_MODE,
        value_fn=lambda d: d.light_auto,
    ),
)

CONNECTION_SWITCH = SwitchEntityDescription(
    key="bluetooth_connection",
    translation_key="bluetooth_connection",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up switches."""
    entities: list[SwitchEntity] = [RorosHettaAutoSwitch(entry, d) for d in AUTO_SWITCHES]
    entities.append(RorosHettaConnectionSwitch(entry, CONNECTION_SWITCH))
    async_add_entities(entities)


class RorosHettaAutoSwitch(RorosHettaEntity, SwitchEntity):
    """Automatic mode (sensor controlled) for fan or light."""

    entity_description: AutoSwitchDescription

    @property
    def is_on(self) -> bool | None:
        """Auto mode enabled."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return self.entity_description.value_fn(live)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable auto mode."""
        await self._send(self.entity_description.command, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable auto mode."""
        await self._send(self.entity_description.command, 0)


class RorosHettaConnectionSwitch(RorosHettaEntity, SwitchEntity):
    """On: Home Assistant holds the connection. Off: released for the phone app."""

    _requires_live_data = False

    @property
    def is_on(self) -> bool:
        """True unless paused."""
        return not self.device.paused

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Show whether the link is actually up."""
        return {
            "connected": self.device.connected,
            "needs_pairing": self.device.needs_pairing,
            "hood_pairing_mode": self.device.pairing_mode,
            "last_error": self.device.last_error,
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Reconnect."""
        async_resume_connection(self.entry)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Release the connection (resumes automatically after the configured time)."""
        await async_pause_connection(self.hass, self.entry)
