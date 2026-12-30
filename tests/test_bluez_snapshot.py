"""Tests for the BlueZ state in diagnostics: only the hood, never other devices."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

_PATH = Path(__file__).parents[1] / "custom_components" / "roros_hetta" / "bluez_pairing.py"
_spec = importlib.util.spec_from_file_location("roros_bluez_snapshot", _PATH)
bluez = importlib.util.module_from_spec(_spec)
sys.modules["roros_bluez_snapshot"] = bluez
_spec.loader.exec_module(bluez)

HOOD = "CA:81:91:B9:61:66"
SERVICE = "0000f00d-1212-efde-1523-785fef13d123"


def _device(address: str, name: str, paired: bool, uuids: list[str]) -> dict:
    return {
        "org.bluez.Device1": {
            "Address": address,
            "Name": name,
            "Alias": name,
            "Paired": paired,
            "UUIDs": uuids,
        }
    }


OBJECTS = {
    "/org/bluez/hci0": {"org.bluez.Adapter1": {"Address": "F4:3B:D8:20:DD:42"}},
    "/org/bluez/hci0/dev_CA_81_91_B9_61_66": _device(HOOD, "Roroshetta Sense", True, []),
    # The hood under its identity address, found by its service.
    "/org/bluez/hci0/dev_D0_00_00_00_00_01": _device(
        "D0:00:00:00:00:01", "Roroshetta Sense", True, [SERVICE.upper()]
    ),
    # Someone's paired phone and an unpaired TV: never listed.
    "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF": _device(
        "AA:BB:CC:DD:EE:FF", "Jane's iPhone", True, []
    ),
    "/org/bluez/hci0/dev_11_22_33_44_55_66": _device("11:22:33:44:55:66", "TV", False, []),
}


def test_only_the_hood_is_listed() -> None:
    devices = bluez.select_hood_devices(OBJECTS, HOOD.lower(), SERVICE)
    assert [d["Address"] for d in devices] == [HOOD, "D0:00:00:00:00:01"]
    assert all("iPhone" not in str(d) and d["Name"] != "TV" for d in devices)
    assert devices[1]["UUIDs"] == [SERVICE]


def test_nothing_when_the_hood_is_unknown() -> None:
    assert (
        bluez.select_hood_devices(
            OBJECTS, "00:00:00:00:00:00", "0000ffff-0000-1000-8000-00805f9b34fb"
        )
        == []
    )
