"""Bluetooth protocol for Safera sensors in Røros Hetta (and other Safera) cooker hoods.

Pure Python, no Home Assistant imports, so it can be unit tested on its own.

The protocol was decoded from the official Safera Android app (v1.10.6):

* Commands are written to the command characteristic as 8 bytes:
  ``uint32 command`` followed by ``uint32 argument``, both little endian.
* Live data is sent as notifications on the live data characteristic.
* The device configuration (an EEPROM image) is read from the config
  characteristic; byte offsets are fixed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
import struct

_BASE = "0000{}-1212-efde-1523-785fef13d123"

SERVICE_UUID = _BASE.format("f00d")
CHAR_LIVE_DATA = _BASE.format("beef")
CHAR_COMMAND = _BASE.format("babe")
CHAR_CONFIG = _BASE.format("dcba")

# Standard Bluetooth Device Information Service characteristics.
CHAR_MODEL_NUMBER = "00002a24-0000-1000-8000-00805f9b34fb"
CHAR_SERIAL_NUMBER = "00002a25-0000-1000-8000-00805f9b34fb"
CHAR_FIRMWARE_REV = "00002a26-0000-1000-8000-00805f9b34fb"
CHAR_HARDWARE_REV = "00002a27-0000-1000-8000-00805f9b34fb"
CHAR_SOFTWARE_REV = "00002a28-0000-1000-8000-00805f9b34fb"
CHAR_MANUFACTURER = "00002a29-0000-1000-8000-00805f9b34fb"

# The app sends keep-alive every 60 s with a 120 s timeout argument.
KEEP_ALIVE_INTERVAL = 60
KEEP_ALIVE_TIMEOUT = 120
# The last keep-alive before Home Assistant restarts asks for a longer timeout, so
# the hood holds the connection until Home Assistant is back.
KEEP_ALIVE_RESTART_TIMEOUT = 600

# Config (EEPROM) byte offsets.
CONFIG_HOOD_MOTOR_SPEED_COUNT = 85
CONFIG_HOOD_LIGHT_STEP_COUNT = 102


class Command(IntEnum):
    """Commands used by the official app that are useful in Home Assistant."""

    BT_KEEP_ALIVE = 0x1002
    SET_HOOD_MOTOR_SPEED_STEP = 0x2001
    SET_HOOD_MOTOR_AUTO_MODE = 0x2004
    SET_HOOD_LIGHT_PRESET = 0x2005
    SET_HOOD_LIGHT_TEMPERATURE = 0x2007
    SET_HOOD_LIGHT_AUTO_MODE = 0x2008
    SET_HOOD_FILTER_CHANGED = 0x2009


class HoodStatus(IntEnum):
    """Bit numbers in the hood status flags."""

    MOTOR_AUTO_ENABLED = 0
    LIGHT_AUTO_ENABLED = 1
    AQ_BASED_AFTER_VENTILATION_ON = 2
    VALVE_OPEN = 3
    AUX1_OUT_ON = 4
    AUX2_OUT_ON = 5
    AUX3_OUT_ON = 6


class HoodError(IntEnum):
    """Bit numbers in the hood error flags."""

    MOTOR1 = 0
    MOTOR2 = 1
    AUX = 2
    VALVE_MOTOR = 3
    VALVE_SENSOR = 4
    PSU_MAIN_24V = 5
    PSU_MAIN_12V = 6
    PSU_MAIN_5V = 7
    PSU_CC = 8
    LAMP = 9


DEVICE_STATES: dict[int, str] = {
    0: "none",
    1: "start",
    2: "idle",
    3: "self_check",
    5: "pairing_rcl2",
    6: "pairing_ble",
    7: "poweroff_warning",
    8: "poweroff",
    9: "fire_warning",
    10: "fire",
    11: "locked_warning",
    12: "locked_poweroff",
    13: "lockoff_power_check",
    14: "lockoff_power_check_warn",
    15: "current_cal",
    16: "remote_maintenance",
}

FIRE_STATES = {"fire_warning", "fire"}


def build_command(command: int, argument: int = 0) -> bytes:
    """Build the 8 byte payload for the command characteristic."""
    return struct.pack("<II", int(command) & 0xFFFFFFFF, int(argument) & 0xFFFFFFFF)


def data_version(length: int) -> int:
    """Live data version, inferred from the payload length like the app does."""
    if length >= 68:
        return 6
    if length >= 59:
        return 5
    if length > 51:
        return 3
    if length > 46:
        return 2
    return 1


@dataclass(slots=True)
class LiveData:
    """Decoded live data (MIU10 B/C format, used by stove guards and hoods)."""

    raw: bytes
    version: int
    ambient_temperature: float | None = None
    surface_temperature: float | None = None
    humidity: float | None = None
    ambient_light: float | None = None
    height: int | None = None
    emf: int | None = None
    air_quality_index: float | None = None
    particle_index: float | None = None
    voc_uba: float | None = None
    co2: float | None = None
    tvoc: float | None = None
    voc_status: int | None = None
    miu_status: int | None = None
    pan_temperature: float | None = None
    connected_accessories: int | None = None
    battery_level: int | None = None
    tilt_angle: int | None = None
    pitch_angle: int | None = None
    device_state: str | None = None
    sensor_errors: int | None = None
    device_clock: int | None = None
    pcu_errors: int | None = None
    stove_type: int | None = None
    alarm: float | None = None
    activity: float | None = None
    power: float | None = None
    # Hood part (version >= 5)
    has_hood_data: bool = False
    light_step: int = 0
    light_brightness: int = 0
    light_color: int = 0
    motor_step: int = 0
    motor1_speed: int = 0
    motor2_speed: int = 0
    filter_dirtiness: int = 0
    hood_status: int = 0
    hood_errors: int = 0
    # Version 6
    sound_loudness: float | None = None
    sound_peak: float | None = None

    def status(self, bit: HoodStatus) -> bool:
        """Return a hood status flag."""
        return bool(self.hood_status & (1 << bit))

    @property
    def motor_auto(self) -> bool:
        """Return True if the fan runs in automatic mode."""
        return self.status(HoodStatus.MOTOR_AUTO_ENABLED)

    @property
    def light_auto(self) -> bool:
        """Return True if the light runs in automatic mode."""
        return self.status(HoodStatus.LIGHT_AUTO_ENABLED)

    @property
    def active_errors(self) -> list[str]:
        """Return the names of active hood errors."""
        return [err.name.lower() for err in HoodError if self.hood_errors & (1 << err)]


def _u8(b: bytes, o: int) -> int:
    return b[o]


def _u16(b: bytes, o: int) -> int:
    return struct.unpack_from("<H", b, o)[0]


def _i16(b: bytes, o: int) -> int:
    return struct.unpack_from("<h", b, o)[0]


def _u32(b: bytes, o: int) -> int:
    return struct.unpack_from("<I", b, o)[0]


class LiveDataError(ValueError):
    """Raised when live data cannot be decoded."""


def parse_live_data(payload: bytes | bytearray) -> LiveData:
    """Decode a live data notification.

    Only the MIU10 B/C layout (payloads shorter than 90 bytes) is handled.
    That is the layout that carries hood data. Offsets below are for data
    version 3 and later; the hood block requires version 5 (>= 64 bytes).
    """
    b = bytes(payload)
    n = len(b)
    if n >= 90:
        raise LiveDataError(f"Unsupported live data layout (air quality sensor, {n} bytes)")
    if n < 52:
        raise LiveDataError(f"Live data too short ({n} bytes)")

    version = data_version(n)
    d = LiveData(raw=b, version=version)

    d.ambient_temperature = round(_u16(b, 0) * 0.01 - 50.0, 2)
    d.surface_temperature = round(_u16(b, 2) * 0.01 - 50.0, 2)
    d.humidity = round(_u16(b, 4) * 0.01, 2)
    d.ambient_light = round(_i16(b, 6) / 32.0, 1)
    d.height = _u8(b, 8)
    d.emf = _u8(b, 9)
    d.air_quality_index = float(_u16(b, 10))
    d.particle_index = round(_u16(b, 12) / 5.0, 1)
    d.voc_uba = round(_u8(b, 14) / 20.0, 2)
    d.co2 = float(_u16(b, 15))
    d.tvoc = float(_u16(b, 17))
    d.voc_status = _u8(b, 19)
    d.miu_status = _u32(b, 20)
    d.pan_temperature = float(_u8(b, 24) * 2)
    d.connected_accessories = _u8(b, 25)
    d.battery_level = _u8(b, 26)
    d.tilt_angle = _i16(b, 29)
    d.pitch_angle = _i16(b, 31)
    d.device_state = DEVICE_STATES.get(_u8(b, 33), "none")
    d.sensor_errors = _u16(b, 34)
    d.device_clock = _u32(b, 36)
    d.pcu_errors = _u16(b, 40)
    d.stove_type = _u8(b, 42)
    d.alarm = float(min(max(_u8(b, 44), 0), 100))
    d.activity = float(min(max(_u8(b, 45), 0), 100))
    d.power = float(_u16(b, 46))

    if version >= 5 and n >= 64:
        d.has_hood_data = True
        d.light_step = _u8(b, 53)
        d.light_brightness = _u8(b, 54)
        d.light_color = _u8(b, 55)
        d.motor_step = _u8(b, 56)
        d.motor1_speed = _u8(b, 57)
        d.motor2_speed = _u8(b, 58)
        d.filter_dirtiness = _u8(b, 59)
        d.hood_status = _u16(b, 60)
        d.hood_errors = _u16(b, 62)

    if version >= 6 and n >= 68:
        d.sound_loudness = round(_i16(b, 64) / 10.0, 1)
        d.sound_peak = round(_i16(b, 66) / 10.0, 1)

    return d


@dataclass(slots=True)
class HoodConfig:
    """The few configuration values the integration needs."""

    raw: bytes = b""
    motor_speed_count: int = 0
    light_step_count: int = 0
    extra: dict[str, int] = field(default_factory=dict)


def parse_config(payload: bytes | bytearray) -> HoodConfig:
    """Decode the configuration (EEPROM) read from the config characteristic."""
    b = bytes(payload)

    def at(offset: int) -> int:
        return b[offset] if offset < len(b) else 0

    return HoodConfig(
        raw=b,
        motor_speed_count=at(CONFIG_HOOD_MOTOR_SPEED_COUNT),
        light_step_count=at(CONFIG_HOOD_LIGHT_STEP_COUNT),
    )


# Safera's Bluetooth company identifier, in the hood's manufacturer data.
SAFERA_COMPANY_ID = 0x072D
# LE General Discoverable Mode, in the advertising flags (AD type 0x01).
_FLAG_GENERAL_DISCOVERABLE = 0x02


def advertised_pairing_mode(raw: bytes | None, manufacturer_data: dict[int, bytes]) -> bool | None:
    """Return True while the hood advertises that it can be paired.

    Once paired, the hood advertises as non-discoverable (flags 0x04) and only
    accepts phones it knows. After its OK button is pressed (or while it has no
    pairing at all) it advertises as discoverable (flags 0x06). The last byte of
    its manufacturer data changes along with it (0x00 open, 0x01 paired), which
    is used when the raw advertisement is not available (some proxies).
    Returns None when neither is known.
    """
    if raw:
        i = 0
        while i + 1 < len(raw):
            length = raw[i]
            if length == 0:
                break
            if raw[i + 1] == 0x01 and length >= 2 and i + 2 < len(raw):
                return bool(raw[i + 2] & _FLAG_GENERAL_DISCOVERABLE)
            i += length + 1
    data = manufacturer_data.get(SAFERA_COMPANY_ID)
    if data and len(data) >= 3:
        return data[2] == 0
    return None
