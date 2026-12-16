"""Tests for letting go of a connection without closing it (no Home Assistant needed)."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace

_PATH = Path(__file__).parents[1] / "custom_components" / "roros_hetta" / "bluez_pairing.py"
_spec = importlib.util.spec_from_file_location("roros_bluez", _PATH)
bluez = importlib.util.module_from_spec(_spec)
sys.modules["roros_bluez"] = bluez
_spec.loader.exec_module(bluez)


class _Bus:
    def __init__(self) -> None:
        self.closed = False

    def disconnect(self) -> None:
        self.closed = True


class _Backend:
    """What release_bluez_link uses of bleak's BlueZ client."""

    def __init__(self, path: str = "/org/bluez/hci0/dev_CA_81_91_B9_61_66") -> None:
        self._device_path = path
        self._bus = _Bus()
        self._disconnect_monitor_event = asyncio.Event()
        self._is_connected = True
        self.cleaned = False

    def _cleanup_all(self) -> None:
        self.cleaned = True


def test_releases_a_local_connection() -> None:
    backend = _Backend()
    bus, monitor = backend._bus, backend._disconnect_monitor_event
    assert bluez.release_bluez_link(SimpleNamespace(_backend=backend))
    # A set monitor event is what stops bleak from sending Disconnect at shutdown.
    assert monitor.is_set()
    assert bus.closed
    assert backend.cleaned
    assert backend._bus is None
    assert backend._is_connected is False


def test_leaves_other_backends_alone() -> None:
    proxy = _Backend(path="CA:81:91:B9:61:66")
    assert not bluez.release_bluez_link(SimpleNamespace(_backend=proxy))
    assert proxy._is_connected
    assert not proxy._bus.closed
    assert not bluez.release_bluez_link(SimpleNamespace(_backend=None))
    assert not bluez.release_bluez_link(SimpleNamespace())


def test_unknown_bleak_is_left_alone() -> None:
    for missing in ("_bus", "_disconnect_monitor_event", "_is_connected"):
        backend = _Backend()
        bus, monitor = backend._bus, backend._disconnect_monitor_event
        delattr(backend, missing)
        assert not bluez.release_bluez_link(SimpleNamespace(_backend=backend))
        assert not bus.closed
        assert not monitor.is_set()
        assert not backend.cleaned
