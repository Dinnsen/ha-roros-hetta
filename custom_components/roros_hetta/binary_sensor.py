"""Binary sensors from the hood status flags."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry
from .entity import RorosHettaEntity
from .protocol import FIRE_STATES, HoodStatus, LiveData

# Live data is pushed by the hood; nothing is polled.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class RorosHettaBinaryDescription(BinarySensorEntityDescription):
    """Binary sensor description."""

    value_fn: Callable[[LiveData], bool]
    hood_only: bool = True


BINARY_SENSORS: tuple[RorosHettaBinaryDescription, ...] = (
    RorosHettaBinaryDescription(
        key="hood_problem",
        translation_key="hood_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.hood_errors != 0,
    ),
    RorosHettaBinaryDescription(
        key="valve_open",
        translation_key="valve_open",
        device_class=BinarySensorDeviceClass.OPENING,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.status(HoodStatus.VALVE_OPEN),
    ),
    RorosHettaBinaryDescription(
        key="after_ventilation",
        translation_key="after_ventilation",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda d: d.status(HoodStatus.AQ_BASED_AFTER_VENTILATION_ON),
    ),
    RorosHettaBinaryDescription(
        key="aux1",
        translation_key="aux1",
        device_class=BinarySensorDeviceClass.POWER,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.status(HoodStatus.AUX1_OUT_ON),
    ),
    RorosHettaBinaryDescription(
        key="aux2",
        translation_key="aux2",
        device_class=BinarySensorDeviceClass.POWER,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.status(HoodStatus.AUX2_OUT_ON),
    ),
    RorosHettaBinaryDescription(
        key="aux3",
        translation_key="aux3",
        device_class=BinarySensorDeviceClass.POWER,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.status(HoodStatus.AUX3_OUT_ON),
    ),
    RorosHettaBinaryDescription(
        key="fire_warning",
        translation_key="fire_warning",
        device_class=BinarySensorDeviceClass.SAFETY,
        hood_only=False,
        value_fn=lambda d: d.device_state in FIRE_STATES,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    async_add_entities(
        [RorosHettaBinarySensor(entry, d) for d in BINARY_SENSORS]
        + [RorosHettaConnectedSensor(entry, CONNECTED)]
    )


class RorosHettaBinarySensor(RorosHettaEntity, BinarySensorEntity):
    """Binary sensor from live data."""

    entity_description: RorosHettaBinaryDescription

    @property
    def is_on(self) -> bool | None:
        """State."""
        live = self.live
        if live is None or (self.entity_description.hood_only and not live.has_hood_data):
            return None
        return self.entity_description.value_fn(live)


CONNECTED = BinarySensorEntityDescription(
    key="connected",
    translation_key="connected",
    device_class=BinarySensorDeviceClass.CONNECTIVITY,
    entity_category=EntityCategory.DIAGNOSTIC,
)


class RorosHettaConnectedSensor(RorosHettaEntity, BinarySensorEntity):
    """Whether Home Assistant is connected to the hood right now."""

    _requires_live_data = False

    @property
    def is_on(self) -> bool:
        """Connected."""
        return self.device.connected
