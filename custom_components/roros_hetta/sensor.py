"""Sensors from the Safera live data."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    LIGHT_LUX,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfPower,
    UnitOfSoundPressure,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant

try:  # Home Assistant 2026.8+
    from homeassistant.const import UnitOfRatio

    PARTS_PER_MILLION = UnitOfRatio.PARTS_PER_MILLION
    PARTS_PER_BILLION = UnitOfRatio.PARTS_PER_BILLION
except ImportError:  # older versions
    from homeassistant.const import (
        CONCENTRATION_PARTS_PER_BILLION as PARTS_PER_BILLION,
        CONCENTRATION_PARTS_PER_MILLION as PARTS_PER_MILLION,
    )
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import RorosHettaConfigEntry
from .device import SaferaHoodDevice
from .entity import RorosHettaEntity
from .protocol import DEVICE_STATES, LiveData

# Live data is pushed by the hood; nothing is polled.
PARALLEL_UPDATES = 0

MEAS = SensorStateClass.MEASUREMENT
DIAG = EntityCategory.DIAGNOSTIC


@dataclass(frozen=True, kw_only=True)
class LiveSensorDescription(SensorEntityDescription):
    """Sensor fed from live data."""

    value_fn: Callable[[LiveData], Any]
    hood_only: bool = False


SENSORS: tuple[LiveSensorDescription, ...] = (
    # --- Hood
    LiveSensorDescription(
        key="filter_dirtiness",
        translation_key="filter_dirtiness",
        native_unit_of_measurement=PERCENTAGE,
        state_class=MEAS,
        hood_only=True,
        value_fn=lambda d: d.filter_dirtiness,
    ),
    LiveSensorDescription(
        key="fan_step",
        translation_key="fan_step",
        state_class=MEAS,
        hood_only=True,
        value_fn=lambda d: d.motor_step,
    ),
    LiveSensorDescription(
        key="light_step",
        translation_key="light_step",
        state_class=MEAS,
        hood_only=True,
        value_fn=lambda d: d.light_step,
    ),
    LiveSensorDescription(
        key="motor1_speed",
        translation_key="motor1_speed",
        state_class=MEAS,
        entity_category=DIAG,
        hood_only=True,
        value_fn=lambda d: d.motor1_speed,
    ),
    LiveSensorDescription(
        key="motor2_speed",
        translation_key="motor2_speed",
        state_class=MEAS,
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        hood_only=True,
        value_fn=lambda d: d.motor2_speed,
    ),
    LiveSensorDescription(
        key="hood_errors",
        translation_key="hood_errors",
        entity_category=DIAG,
        hood_only=True,
        value_fn=lambda d: ", ".join(d.active_errors) or "ok",
    ),
    # --- Climate / air
    LiveSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=MEAS,
        suggested_display_precision=1,
        value_fn=lambda d: d.ambient_temperature,
    ),
    LiveSensorDescription(
        key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=MEAS,
        suggested_display_precision=0,
        value_fn=lambda d: d.humidity,
    ),
    LiveSensorDescription(
        key="surface_temperature",
        translation_key="surface_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=MEAS,
        suggested_display_precision=1,
        value_fn=lambda d: d.surface_temperature,
    ),
    LiveSensorDescription(
        key="pan_temperature",
        translation_key="pan_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=MEAS,
        value_fn=lambda d: d.pan_temperature,
    ),
    LiveSensorDescription(
        key="illuminance",
        device_class=SensorDeviceClass.ILLUMINANCE,
        native_unit_of_measurement=LIGHT_LUX,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.ambient_light,
    ),
    LiveSensorDescription(
        key="air_quality_index",
        device_class=SensorDeviceClass.AQI,
        state_class=MEAS,
        value_fn=lambda d: d.air_quality_index,
    ),
    LiveSensorDescription(
        key="particle_index",
        translation_key="particle_index",
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.particle_index,
    ),
    LiveSensorDescription(
        key="co2",
        device_class=SensorDeviceClass.CO2,
        native_unit_of_measurement=PARTS_PER_MILLION,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.co2,
    ),
    LiveSensorDescription(
        key="tvoc",
        device_class=SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS,
        native_unit_of_measurement=PARTS_PER_BILLION,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.tvoc,
    ),
    LiveSensorDescription(
        key="voc_uba",
        translation_key="voc_uba",
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.voc_uba,
    ),
    LiveSensorDescription(
        key="sound_level",
        translation_key="sound_level",
        device_class=SensorDeviceClass.SOUND_PRESSURE,
        native_unit_of_measurement=UnitOfSoundPressure.DECIBEL,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.sound_loudness,
    ),
    LiveSensorDescription(
        key="sound_peak",
        translation_key="sound_peak",
        device_class=SensorDeviceClass.SOUND_PRESSURE,
        native_unit_of_measurement=UnitOfSoundPressure.DECIBEL,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.sound_peak,
    ),
    # --- Cooking / stove guard
    LiveSensorDescription(
        key="cooking_activity",
        translation_key="cooking_activity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=MEAS,
        value_fn=lambda d: d.activity,
    ),
    LiveSensorDescription(
        key="alarm_level",
        translation_key="alarm_level",
        native_unit_of_measurement=PERCENTAGE,
        state_class=MEAS,
        value_fn=lambda d: d.alarm,
    ),
    LiveSensorDescription(
        key="stove_power",
        translation_key="stove_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=MEAS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.power,
    ),
    LiveSensorDescription(
        key="device_state",
        translation_key="device_state",
        device_class=SensorDeviceClass.ENUM,
        options=sorted(set(DEVICE_STATES.values())),
        value_fn=lambda d: d.device_state,
    ),
    # --- Diagnostics
    LiveSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=MEAS,
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.battery_level,
    ),
    LiveSensorDescription(
        key="sensor_errors",
        translation_key="sensor_errors",
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.sensor_errors,
    ),
    LiveSensorDescription(
        key="pcu_errors",
        translation_key="pcu_errors",
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.pcu_errors,
    ),
    LiveSensorDescription(
        key="miu_status",
        translation_key="miu_status",
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda d: f"0x{d.miu_status:08x}" if d.miu_status is not None else None,
    ),
    LiveSensorDescription(
        key="data_version",
        translation_key="data_version",
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.version,
    ),
)


@dataclass(frozen=True, kw_only=True)
class DeviceSensorDescription(SensorEntityDescription):
    """Sensor fed from the connection itself."""

    value_fn: Callable[[SaferaHoodDevice], Any]


DEVICE_SENSORS: tuple[DeviceSensorDescription, ...] = (
    DeviceSensorDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=MEAS,
        entity_category=DIAG,
        entity_registry_enabled_default=False,
        value_fn=lambda dev: dev.rssi,
    ),
    DeviceSensorDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=DIAG,
        value_fn=lambda dev: dev.last_update,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RorosHettaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    entities: list[SensorEntity] = [RorosHettaSensor(entry, d) for d in SENSORS]
    entities += [RorosHettaDeviceSensor(entry, d) for d in DEVICE_SENSORS]
    async_add_entities(entities)


class RorosHettaSensor(RorosHettaEntity, SensorEntity):
    """Live data sensor."""

    entity_description: LiveSensorDescription

    @property
    def native_value(self) -> Any:
        """Current value."""
        live = self.live
        if live is None or (self.entity_description.hood_only and not live.has_hood_data):
            return None
        return self.entity_description.value_fn(live)


class RorosHettaDeviceSensor(RorosHettaEntity, SensorEntity):
    """Connection diagnostics."""

    entity_description: DeviceSensorDescription
    _requires_live_data = False

    @property
    def native_value(self) -> int | datetime | None:
        """Current value."""
        return self.entity_description.value_fn(self.device)
