"""Hood fan (extraction motor)."""

from __future__ import annotations

import math
from typing import Any, ClassVar

from homeassistant.components.fan import FanEntity, FanEntityDescription, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import percentage_to_ranged_value, ranged_value_to_percentage

from . import RorosHettaConfigEntry
from .const import FALLBACK_MOTOR_SPEED_COUNT
from .entity import RorosHettaEntity
from .protocol import Command

# One command at a time per entity.
PARALLEL_UPDATES = 1

PRESET_AUTO = "auto"

FAN = FanEntityDescription(key="fan", translation_key="fan", name=None)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the fan."""
    async_add_entities([RorosHettaFan(entry, FAN)])


class RorosHettaFan(RorosHettaEntity, FanEntity):
    """The hood's extraction fan: manual steps plus automatic mode."""

    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )
    _attr_preset_modes: ClassVar[list[str]] = [PRESET_AUTO]

    @property
    def _steps(self) -> int:
        return self.device.config.motor_speed_count or FALLBACK_MOTOR_SPEED_COUNT

    @property
    def speed_count(self) -> int:
        """Number of manual steps."""
        return self._steps

    @property
    def is_on(self) -> bool | None:
        """Fan running."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return live.motor_step > 0

    @property
    def percentage(self) -> int | None:
        """Current step as percentage."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        if live.motor_step <= 0:
            return 0
        step = min(live.motor_step, self._steps)
        return ranged_value_to_percentage((1, self._steps), step)

    @property
    def preset_mode(self) -> str | None:
        """Auto when the hood controls the fan itself."""
        if (live := self.live) is None or not live.has_hood_data or not live.motor_auto:
            return None
        return PRESET_AUTO

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the raw step for automations."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return {"step": live.motor_step}

    async def async_set_percentage(self, percentage: int) -> None:
        """Set a manual step (0 turns the fan off)."""
        if percentage <= 0:
            await self._send(Command.SET_HOOD_MOTOR_SPEED_STEP, 0)
            return
        step = math.ceil(percentage_to_ranged_value((1, self._steps), percentage))
        await self._send(Command.SET_HOOD_MOTOR_SPEED_STEP, max(1, min(step, self._steps)))

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Enable automatic mode."""
        await self._send(Command.SET_HOOD_MOTOR_AUTO_MODE, 1)

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on at a step, in auto mode, or at step 1."""
        if preset_mode == PRESET_AUTO:
            await self.async_set_preset_mode(preset_mode)
        elif percentage is not None:
            await self.async_set_percentage(percentage)
        else:
            await self._send(Command.SET_HOOD_MOTOR_SPEED_STEP, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the fan off, exactly like the OFF button in the app.

        Automatic mode is left as it is; use the "Automatic fan" switch to
        turn it off.
        """
        await self._send(Command.SET_HOOD_MOTOR_SPEED_STEP, 0)
