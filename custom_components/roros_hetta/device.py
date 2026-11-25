"""Persistent Bluetooth connection to a Safera hood sensor."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
import contextlib
from datetime import datetime
import logging
from typing import Any

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    BleakNotFoundError,
    establish_connection,
)

from homeassistant.util import dt as dt_util

from .const import RECONNECT_MAX_DELAY, RECONNECT_MIN_DELAY
from .protocol import (
    CHAR_COMMAND,
    CHAR_CONFIG,
    CHAR_FIRMWARE_REV,
    CHAR_HARDWARE_REV,
    CHAR_LIVE_DATA,
    CHAR_MANUFACTURER,
    CHAR_MODEL_NUMBER,
    CHAR_SERIAL_NUMBER,
    CHAR_SOFTWARE_REV,
    KEEP_ALIVE_INTERVAL,
    KEEP_ALIVE_TIMEOUT,
    Command,
    HoodConfig,
    LiveData,
    LiveDataError,
    build_command,
    parse_config,
    parse_live_data,
)

_LOGGER = logging.getLogger(__name__)

DIS_CHARACTERISTICS = {
    "model": CHAR_MODEL_NUMBER,
    "serial_number": CHAR_SERIAL_NUMBER,
    "firmware": CHAR_FIRMWARE_REV,
    "hardware": CHAR_HARDWARE_REV,
    "software": CHAR_SOFTWARE_REV,
    "manufacturer": CHAR_MANUFACTURER,
}


class SaferaHoodDevice:
    """Keeps a connection open, receives live data and sends commands."""

    def __init__(self, ble_device: BLEDevice, name: str) -> None:
        """Initialise."""
        self._ble_device = ble_device
        self.name = name
        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._runner: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._disconnected = asyncio.Event()
        self._paused = False
        self._wake = asyncio.Event()
        self._listeners: list[Callable[[], None]] = []
        self._write_with_response = True

        self.live: LiveData | None = None
        self.config = HoodConfig()
        self.info: dict[str, str] = {}
        self.last_error: str | None = None
        self.last_update: datetime | None = None
        self.last_unparsed: bytes | None = None
        self.rssi: int | None = None

    # ------------------------------------------------------------------ state
    @property
    def address(self) -> str:
        """Bluetooth address."""
        return self._ble_device.address

    @property
    def connected(self) -> bool:
        """Return True while connected."""
        return self._client is not None and self._client.is_connected

    @property
    def paused(self) -> bool:
        """Return True while the connection is released for the phone app."""
        return self._paused

    def set_ble_device(self, ble_device: BLEDevice, rssi: int | None = None) -> None:
        """Update the BLEDevice from a new advertisement."""
        self._ble_device = ble_device
        if rssi is not None:
            self.rssi = rssi

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register a callback for state changes."""
        self._listeners.append(listener)

        def _remove() -> None:
            self._listeners.remove(listener)

        return _remove

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    # -------------------------------------------------------------- lifecycle
    def start(self, create_task: Callable[[Coroutine[Any, Any, None]], asyncio.Task]) -> None:
        """Start the connection loop (create_task should make a background task)."""
        if self._runner is None:
            self._stop.clear()
            self._runner = create_task(self._run())

    async def stop(self) -> None:
        """Stop the connection loop and disconnect."""
        self._stop.set()
        self._wake.set()
        self._disconnected.set()
        if self._runner:
            self._runner.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._runner
            self._runner = None
        await self._disconnect()

    async def pause(self) -> None:
        """Release the connection so the phone app can connect."""
        self._paused = True
        self._disconnected.set()
        await self._disconnect()
        self._notify()

    def resume(self) -> None:
        """Take the connection back."""
        self._paused = False
        self._wake.set()
        self._notify()

    async def _run(self) -> None:
        delay = RECONNECT_MIN_DELAY
        while not self._stop.is_set():
            if self._paused:
                self._wake.clear()
                await self._wake.wait()
                continue
            try:
                await self._connect()
                delay = RECONNECT_MIN_DELAY
                await self._keep_alive_loop()
            except asyncio.CancelledError:
                raise
            except (BleakError, BleakNotFoundError, TimeoutError, OSError) as err:
                self.last_error = str(err) or type(err).__name__
                _LOGGER.debug("%s: connection failed: %s", self.name, self.last_error)
            except Exception:
                _LOGGER.exception("%s: unexpected error", self.name)
            await self._disconnect()
            self._notify()
            if self._stop.is_set():
                break
            if not self._paused:
                self._wake.clear()
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._wake.wait(), delay)
                delay = min(delay * 2, RECONNECT_MAX_DELAY)

    async def _connect(self) -> None:
        _LOGGER.debug("%s: connecting to %s", self.name, self.address)
        self._disconnected.clear()
        client = await establish_connection(
            BleakClientWithServiceCache,
            self._ble_device,
            self.name,
            disconnected_callback=self._on_disconnect,
            ble_device_callback=lambda: self._ble_device,
        )
        self._client = client
        self.last_error = None
        char = client.services.get_characteristic(CHAR_COMMAND)
        if char is None or client.services.get_characteristic(CHAR_LIVE_DATA) is None:
            raise BleakError("Safera service not found on device")
        self._write_with_response = "write" in char.properties

        if not self.info:
            for key, uuid in DIS_CHARACTERISTICS.items():
                try:
                    value = await client.read_gatt_char(uuid)
                except (BleakError, TimeoutError):
                    continue
                text = bytes(value).split(b"\0", 1)[0].decode("utf-8", "replace").strip()
                if text:
                    self.info[key] = text

        try:
            self.config = parse_config(await client.read_gatt_char(CHAR_CONFIG))
        except (BleakError, TimeoutError) as err:
            _LOGGER.warning("%s: could not read configuration: %s", self.name, err)

        await client.start_notify(CHAR_LIVE_DATA, self._on_live_data)
        await self._write(Command.BT_KEEP_ALIVE, KEEP_ALIVE_TIMEOUT)
        _LOGGER.debug(
            "%s: connected (fan steps %s, light steps %s)",
            self.name,
            self.config.motor_speed_count,
            self.config.light_step_count,
        )
        self._notify()

    async def _keep_alive_loop(self) -> None:
        while self.connected and not self._stop.is_set() and not self._paused:
            try:
                await asyncio.wait_for(self._disconnected.wait(), KEEP_ALIVE_INTERVAL)
            except TimeoutError:
                await self._write(Command.BT_KEEP_ALIVE, KEEP_ALIVE_TIMEOUT)
            else:
                return

    async def _disconnect(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            with contextlib.suppress(BleakError):
                await client.disconnect()

    def _on_disconnect(self, _client: Any) -> None:
        _LOGGER.debug("%s: disconnected", self.name)
        self._disconnected.set()

    def _on_live_data(self, _sender: Any, data: bytearray) -> None:
        try:
            self.live = parse_live_data(data)
        except LiveDataError as err:
            self.last_unparsed = bytes(data)
            _LOGGER.debug("%s: %s: %s", self.name, err, bytes(data).hex())
            return
        self.last_update = dt_util.utcnow()
        self._notify()

    # --------------------------------------------------------------- commands
    async def _write(self, command: Command, argument: int) -> None:
        if not self.connected:
            raise BleakError("Not connected")
        async with self._lock:
            assert self._client is not None
            await self._client.write_gatt_char(
                CHAR_COMMAND,
                build_command(command, argument),
                response=self._write_with_response,
            )

    async def send(self, command: Command, argument: int = 0) -> None:
        """Send a command; raises if the hood is not connected."""
        _LOGGER.debug("%s: send %s(%s)", self.name, command.name, argument)
        await self._write(command, argument)
