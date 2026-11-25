"""Hood light."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry
from .const import FALLBACK_LIGHT_STEP_COUNT
from .entity import RorosHettaEntity
from .protocol import Command

# One command at a time per entity.
PARALLEL_UPDATES = 1

LIGHT = LightEntityDescription(key="light", translation_key="light")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the light."""
    async_add_entities([RorosHettaLight(entry, LIGHT)])


class RorosHettaLight(RorosHettaEntity, LightEntity):
    """The hood light; brightness is mapped onto the hood's light steps."""

    _last_step: int | None = None

    @property
    def _steps(self) -> int:
        return self.device.config.light_step_count or FALLBACK_LIGHT_STEP_COUNT

    @property
    def color_mode(self) -> ColorMode:
        """Brightness if the hood has more than one step."""
        return ColorMode.BRIGHTNESS if self._steps > 1 else ColorMode.ONOFF

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        """Supported color modes."""
        return {self.color_mode}

    @property
    def is_on(self) -> bool | None:
        """Light on."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return live.light_step > 0

    @property
    def brightness(self) -> int | None:
        """Step mapped to 1-255."""
        if (live := self.live) is None or not live.has_hood_data or live.light_step <= 0:
            return None
        return max(1, round(min(live.light_step, self._steps) * 255 / self._steps))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose step and the hood's own brightness value."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return {
            "step": live.light_step,
            "step_count": self._steps,
            "hood_brightness": live.light_brightness,
        }

    @callback
    def async_write_ha_state(self) -> None:
        """Remember the last step used, so turn_on can restore it."""
        if (live := self.live) is not None and live.light_step > 0:
            self._last_step = live.light_step
        super().async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on at a step derived from brightness, or the last used step."""
        if ATTR_BRIGHTNESS in kwargs:
            step = round(kwargs[ATTR_BRIGHTNESS] * self._steps / 255)
        else:
            step = self._last_step or self._steps
        await self._send(Command.SET_HOOD_LIGHT_PRESET, max(1, min(step, self._steps)))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self._send(Command.SET_HOOD_LIGHT_PRESET, 0)
