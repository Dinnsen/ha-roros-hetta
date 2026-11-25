"""Light colour temperature (warm/cold balance) as a 0-100 % number."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry
from .entity import RorosHettaEntity
from .protocol import Command

# One command at a time per entity.
PARALLEL_UPDATES = 1

LIGHT_COLOR = NumberEntityDescription(
    key="light_color",
    translation_key="light_color",
    native_min_value=0,
    native_max_value=100,
    native_step=1,
    native_unit_of_measurement=PERCENTAGE,
    mode=NumberMode.SLIDER,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up numbers."""
    async_add_entities([RorosHettaLightColor(entry, LIGHT_COLOR)])


class RorosHettaLightColor(RorosHettaEntity, NumberEntity):
    """Same slider as in the app (0-255 on the wire, shown as 0-100 %)."""

    @property
    def native_value(self) -> float | None:
        """Current value."""
        if (live := self.live) is None or not live.has_hood_data:
            return None
        return round(live.light_color * 100 / 255)

    async def async_set_native_value(self, value: float) -> None:
        """Set the colour."""
        raw = max(0, min(255, round(value * 255 / 100)))
        await self._send(Command.SET_HOOD_LIGHT_TEMPERATURE, raw)
