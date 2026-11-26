"""Tests for the protocol module (no Home Assistant needed)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import struct
import sys

import pytest

_PATH = Path(__file__).parents[1] / "custom_components" / "roros_hetta" / "protocol.py"
_spec = importlib.util.spec_from_file_location("roros_protocol", _PATH)
protocol = importlib.util.module_from_spec(_spec)
sys.modules["roros_protocol"] = protocol
_spec.loader.exec_module(protocol)


def _packet(length: int = 68) -> bytearray:
    b = bytearray(length)
    struct.pack_into("<H", b, 0, int((21.5 + 50) / 0.01))  # ambient 21.5 °C
    struct.pack_into("<H", b, 2, int((30.0 + 50) / 0.01))  # surface 30 °C
    struct.pack_into("<H", b, 4, 4550)  # 45.5 %
    struct.pack_into("<h", b, 6, 320)  # light 10.0
    struct.pack_into("<H", b, 10, 42)  # AQI
    struct.pack_into("<H", b, 15, 600)  # CO2
    struct.pack_into("<H", b, 17, 150)  # TVOC
    b[24] = 60  # pan temp 120
    b[33] = 2  # idle
    b[44] = 5
    b[45] = 37
    struct.pack_into("<H", b, 46, 1800)
    if length >= 64:
        b[53] = 2  # light step
        b[54] = 200
        b[55] = 128
        b[56] = 3  # fan step
        b[57] = 180
        b[58] = 0
        b[59] = 72  # filter
        struct.pack_into("<H", b, 60, 0b011)  # motor+light auto
        struct.pack_into("<H", b, 62, 1 << 9)  # lamp error
    if length >= 68:
        struct.pack_into("<h", b, 64, 452)
        struct.pack_into("<h", b, 66, 701)
    return b


def test_build_command() -> None:
    assert protocol.build_command(protocol.Command.SET_HOOD_MOTOR_SPEED_STEP, 3) == bytes(
        [0x01, 0x20, 0, 0, 3, 0, 0, 0]
    )
    assert protocol.build_command(protocol.Command.BT_KEEP_ALIVE, 120).hex() == "0210000078000000"


@pytest.mark.parametrize(
    ("length", "version"), [(46, 1), (47, 2), (52, 3), (58, 3), (59, 5), (64, 5), (68, 6), (80, 6)]
)
def test_data_version(length: int, version: int) -> None:
    assert protocol.data_version(length) == version


def test_parse_v6() -> None:
    d = protocol.parse_live_data(_packet(68))
    assert d.version == 6
    assert d.ambient_temperature == pytest.approx(21.5, abs=0.01)
    assert d.surface_temperature == pytest.approx(30.0, abs=0.01)
    assert d.humidity == pytest.approx(45.5)
    assert d.ambient_light == 10.0
    assert d.air_quality_index == 42
    assert d.co2 == 600
    assert d.tvoc == 150
    assert d.pan_temperature == 120
    assert d.device_state == "idle"
    assert d.alarm == 5 and d.activity == 37 and d.power == 1800
    assert d.has_hood_data
    assert (d.light_step, d.light_brightness, d.light_color) == (2, 200, 128)
    assert (d.motor_step, d.motor1_speed, d.filter_dirtiness) == (3, 180, 72)
    assert d.motor_auto and d.light_auto
    assert not d.status(protocol.HoodStatus.VALVE_OPEN)
    assert d.active_errors == ["lamp"]
    assert d.sound_loudness == 45.2 and d.sound_peak == 70.1


def test_parse_v5_has_hood_but_no_sound() -> None:
    d = protocol.parse_live_data(_packet(64))
    assert d.version == 5 and d.has_hood_data
    assert d.sound_loudness is None


def test_parse_old_has_no_hood() -> None:
    d = protocol.parse_live_data(_packet(56))
    assert not d.has_hood_data
    assert d.motor_step == 0


@pytest.mark.parametrize("length", [10, 51, 90, 100])
def test_parse_rejects(length: int) -> None:
    with pytest.raises(protocol.LiveDataError):
        protocol.parse_live_data(bytes(length))


def test_parse_config() -> None:
    raw = bytearray(200)
    raw[85] = 5
    raw[102] = 3
    cfg = protocol.parse_config(raw)
    assert cfg.motor_speed_count == 5 and cfg.light_step_count == 3
    assert protocol.parse_config(b"\x00" * 10).motor_speed_count == 0


def test_advertised_pairing_mode() -> None:
    """Flags 0x06 = pairable, 0x04 = paired; manufacturer data as fallback."""
    advertised_pairing_mode = protocol.advertised_pairing_mode
    paired = bytes.fromhex("020104") + bytes.fromhex("06ff2d07000101")
    pairable = bytes.fromhex("020106") + bytes.fromhex("06ff2d07000100")
    assert advertised_pairing_mode(paired, {}) is False
    assert advertised_pairing_mode(pairable, {}) is True
    assert advertised_pairing_mode(None, {0x072D: b"\x00\x01\x01"}) is False
    assert advertised_pairing_mode(None, {0x072D: b"\x00\x01\x00"}) is True
    assert advertised_pairing_mode(None, {}) is None
