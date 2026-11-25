"""Buttons."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry
from .entity import RorosHettaEntity
from .protocol import Command

# One command at a time per entity.
PARALLEL_UPDATES = 1

FILTER_RESET = ButtonEntityDescription(
    key="filter_reset",
    translation_key="filter_reset",
    entity_category=EntityCategory.CONFIG,
)


PAIR = ButtonEntityDescription(
    key="pair",
    translation_key="pair",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up buttons."""
    async_add_entities([RorosHettaFilterReset(entry, FILTER_RESET), RorosHettaPair(entry, PAIR)])


class RorosHettaFilterReset(RorosHettaEntity, ButtonEntity):
    """Tell the hood that the grease filter has been cleaned/replaced."""

    async def async_press(self) -> None:
        """Reset the filter counter."""
        await self._send(Command.SET_HOOD_FILTER_CHANGED, 0)


class RorosHettaPair(RorosHettaEntity, ButtonEntity):
    """Pair with the hood now, after its OK button has opened the pairing window."""

    _requires_live_data = False

    async def async_press(self) -> None:
        """Connect again and pair."""
        await self.device.request_pairing()
