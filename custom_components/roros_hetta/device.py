"""Persistent Bluetooth connection to a Safera hood sensor."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
import contextlib
from datetime import datetime
import logging
import time
from typing import Any

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    BleakNotFoundError,
    establish_connection,
)

from homeassistant.util import dt as dt_util

from .bluez_pairing import (
    BluezDeviceNotFound,
    BluezPairingError,
    BluezPairingSession,
    async_bluez_pair,
    async_bluez_remove_bond,
    async_bluez_snapshot,
    release_bluez_link,
)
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
    KEEP_ALIVE_RESTART_TIMEOUT,
    KEEP_ALIVE_TIMEOUT,
    SERVICE_UUID,
    Command,
    HoodConfig,
    LiveData,
    LiveDataError,
    build_command,
    parse_config,
    parse_live_data,
)

_LOGGER = logging.getLogger(__name__)

# Seconds before a single GATT operation (read, write, subscribe) is given up.
GATT_TIMEOUT = 15
# Seconds to wait for Bluetooth pairing (bonding) to complete.
PAIR_TIMEOUT = 30
# Reconnect delay while the hood waits to be paired (its pairing window is 3 minutes).
PAIRING_RETRY_DELAY = 20
# Seconds after 'Pair with hood' during which the integration pairs: the hood's
# pairing window. Outside it the hood does not keep a bond, so pairing then only
# leaves a key behind that the hood rejects.
PAIRING_WINDOW = 180
# Seconds for BlueZ to see the hood again after its old bond was removed.
REDISCOVER_DELAY = 3
# Seconds before reconnecting when the hood drops the link right after pairing.
AFTER_PAIRING_DELAY = 2
# Seconds without a connection before asking to press the OK button.
LOST_AFTER = 120
# Least seconds between two automatic pairings.
AUTO_PAIR_INTERVAL = 60

PAIRING_HINT = (
    "Pairing needed: press the OK button on the hood's Safera sensor, "
    "then press 'Pair with hood' within 3 minutes"
)


class PairingRequiredError(BleakError):
    """The hood connected but does not answer before it has been paired."""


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
        self._needs_pairing = False
        self._pair_until = 0.0
        self._forget_pending = False
        self._just_paired = False
        self._agent = BluezPairingSession(ble_device.address)
        self._create_task: Callable[[Coroutine[Any, Any, None]], asyncio.Task] | None = None
        self._ever_connected = False
        self._disconnected_at: float | None = time.monotonic()
        self._last_auto_pair = 0.0
        self.pairing_mode: bool | None = None

        self.live: LiveData | None = None
        self.config = HoodConfig()
        self.info: dict[str, str] = {}
        self.last_error: str | None = None
        self.last_update: datetime | None = None
        self.last_unparsed: bytes | None = None
        self.rssi: int | None = None
        # True when this run took over a connection kept over a restart, False
        # when it had to connect, None before the first connection.
        self.link_taken_over: bool | None = None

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
    def needs_pairing(self) -> bool:
        """Return True while the hood waits to be paired."""
        return self._needs_pairing

    @property
    def pairing_allowed(self) -> bool:
        """Return True within the pairing window opened by 'Pair with hood'."""
        return time.monotonic() < self._pair_until

    @property
    def lost(self) -> bool:
        """Return True when the hood was connected but has been out of reach a while.

        A paired hood only accepts Home Assistant again after its OK button is
        pressed, so this is when to ask for it.
        """
        # After a restart there was no connection yet; a hood that advertises as
        # paired will not let us in until the OK button is pressed either.
        return (
            (self._ever_connected or self.pairing_mode is False)
            and not self.connected
            and not self._paused
            and self._disconnected_at is not None
            and time.monotonic() - self._disconnected_at > LOST_AFTER
        )

    @property
    def paused(self) -> bool:
        """Return True while the connection is released for the phone app."""
        return self._paused

    def set_ble_device(self, ble_device: BLEDevice, rssi: int | None = None) -> None:
        """Update the BLEDevice from a new advertisement."""
        self._ble_device = ble_device
        if rssi is not None:
            self.rssi = rssi

    def update_pairing_mode(self, pairing_mode: bool | None) -> None:
        """Handle the pairing mode the hood advertises.

        When a paired hood starts advertising as pairable (its OK button was
        pressed) while Home Assistant is not connected, pair and connect right
        away, without the 'Pair with hood' button.
        """
        if pairing_mode is None or pairing_mode == self.pairing_mode:
            return
        previous, self.pairing_mode = self.pairing_mode, pairing_mode
        _LOGGER.info(
            "%s: hood advertises %s",
            self.name,
            "pairing mode" if pairing_mode else "paired mode",
        )
        self._notify()
        if (
            pairing_mode
            and previous is False
            and not self.connected
            and not self._paused
            and not self.pairing_allowed
            and self._create_task is not None
            and time.monotonic() - self._last_auto_pair > AUTO_PAIR_INTERVAL
        ):
            self._last_auto_pair = time.monotonic()
            _LOGGER.info("%s: OK button pressed on the hood; pairing", self.name)
            self._create_task(self.request_pairing())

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
        self._create_task = create_task
        if self._runner is None:
            self._stop.clear()
            self._runner = create_task(self._run())

    async def stop(self, *, keep_link: bool = False) -> None:
        """Stop the connection loop and disconnect.

        With keep_link the connection stays open in BlueZ, so Home Assistant can
        take it over after a restart: a paired hood does not let it connect again
        before its OK button is pressed. When it cannot be kept, disconnect.
        """
        self._stop.set()
        self._wake.set()
        self._disconnected.set()
        if self._runner:
            self._runner.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._runner
            self._runner = None
        if keep_link and await self._leave_link_open():
            _LOGGER.debug("%s: connection kept open for Home Assistant to take over", self.name)
        await self._disconnect()
        await self._agent.stop()

    async def _leave_link_open(self) -> bool:
        """Let go of the connection without closing it. False: nothing was done."""
        client = self._client
        # _disconnected_at is None only while a session with the hood is running.
        if client is None or not self.connected or self._disconnected_at is not None:
            return False
        try:
            await self._write(Command.BT_KEEP_ALIVE, KEEP_ALIVE_RESTART_TIMEOUT)
        except (BleakError, TimeoutError, OSError, EOFError) as err:
            _LOGGER.debug("%s: not keeping the connection: %s", self.name, err)
            return False
        # The hood may have dropped the link while the keep-alive was sent.
        if self._client is not client or not self.connected:
            return False
        if not release_bluez_link(client):
            return False
        self._client = None
        self._disconnected_at = time.monotonic()
        return True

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

    async def request_pairing(self) -> None:
        """Pair from scratch, right away and for the next 3 minutes.

        Called after the OK button on the hood's sensor has been pressed, which
        opens the hood's pairing window for 3 minutes.
        """
        self._needs_pairing = True
        self._pair_until = time.monotonic() + PAIRING_WINDOW
        self._forget_pending = True
        self._paused = False
        if self.connected:
            self._disconnected.set()
            await self._disconnect()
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
                if self._forget_pending:
                    # Only once per button press: a bond made in this window is kept.
                    self._forget_pending = False
                    await self._forget_bond()
                await self._connect()
                delay = RECONNECT_MIN_DELAY
                await self._keep_alive_loop()
            except asyncio.CancelledError:
                raise
            except PairingRequiredError as err:
                self.last_error = str(err)
                _LOGGER.warning("%s: %s", self.name, err)
            except (BleakError, BleakNotFoundError, TimeoutError, OSError) as err:
                self.last_error = str(err) or type(err).__name__
                if self._needs_pairing and not self.pairing_allowed:
                    self.last_error = f"{PAIRING_HINT} ({self.last_error})"
                if self._needs_pairing and _LOGGER.isEnabledFor(logging.DEBUG):
                    _LOGGER.debug(
                        "%s: BlueZ devices: %s", self.name, await self.async_bluez_state()
                    )
                _LOGGER.debug("%s: connection failed: %s", self.name, self.last_error)
            except Exception:
                _LOGGER.exception("%s: unexpected error", self.name)
            await self._disconnect()
            if self._agent.active:
                if self.pairing_allowed:
                    await self._check_bonded()
                else:
                    await self._agent.stop()
            self._notify()
            if self._stop.is_set():
                break
            if not self._paused:
                # A wake-up (resume, pairing request) set meanwhile is kept, so
                # the next attempt starts at once.
                # The hood drops the link after pairing: reconnect soon, with the new bond.
                wait = AFTER_PAIRING_DELAY if self._just_paired else delay
                self._just_paired = False
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._wake.wait(), wait)
                self._wake.clear()
                if self._needs_pairing and self.pairing_allowed:
                    delay = PAIRING_RETRY_DELAY
                else:
                    delay = min(delay * 2, RECONNECT_MAX_DELAY)

    async def _connect(self) -> None:
        _LOGGER.debug("%s: connecting to %s", self.name, self.address)
        self._disconnected.clear()
        pairing = self._needs_pairing and self.pairing_allowed
        if pairing:
            await self._start_agent()
        elif self._agent.active:
            await self._agent.stop()
        taken_over = self.link_taken_over is None and await self._link_open()
        client = await establish_connection(
            BleakClientWithServiceCache,
            self._ble_device,
            self.name,
            disconnected_callback=self._on_disconnect,
            ble_device_callback=lambda: self._ble_device,
        )
        self._client = client
        # Failed attempts inside establish_connection call the disconnect callback
        # too; that must not end this, the successful connection.
        self._disconnected.clear()
        char = client.services.get_characteristic(CHAR_COMMAND)
        if char is None or client.services.get_characteristic(CHAR_LIVE_DATA) is None:
            raise BleakError("Safera service not found on device")
        self._write_with_response = "write" in char.properties

        if pairing and not self._agent.active:
            # No local BlueZ (an ESPHome proxy): ask the backend to pair. With our
            # agent in place, the hood starts the pairing itself, like with a phone.
            await self._pair(client)

        try:
            await self._start_session(client)
        except (BleakError, TimeoutError) as err:
            # A hood that only talks to paired devices leaves the requests of an
            # unknown device unanswered (or rejects them). Pair on the next try.
            self._needs_pairing = True
            detail = str(err) or type(err).__name__
            _LOGGER.debug("%s: no answer from the hood: %s", self.name, detail)
            raise PairingRequiredError(f"{PAIRING_HINT} ({detail})") from err
        if self._agent.active:
            await self._agent.stop()
            await self.async_log_bluez_state()
        self._needs_pairing = False
        self._pair_until = 0.0

        if self.link_taken_over is None:
            self.link_taken_over = taken_over
            if taken_over:
                _LOGGER.debug("%s: took over the connection kept open", self.name)
        self._ever_connected = True
        self._disconnected_at = None
        self.last_error = None
        _LOGGER.debug(
            "%s: connected (fan steps %s, light steps %s)",
            self.name,
            self.config.motor_speed_count,
            self.config.light_step_count,
        )
        self._notify()

    async def async_bluez_state(self) -> list[dict[str, Any]] | str:
        """What BlueZ knows about the hood (for diagnostics and the log)."""
        try:
            return await async_bluez_snapshot(self.address, SERVICE_UUID)
        except (BluezPairingError, OSError) as err:
            return f"unavailable: {err}"

    async def _link_open(self) -> bool:
        """Return True when BlueZ already holds a connection to the hood."""
        try:
            state = await self.async_bluez_state()
        except Exception:  # only used to tell; never in the way of connecting
            _LOGGER.debug("%s: could not ask BlueZ", self.name, exc_info=True)
            return False
        return isinstance(state, list) and any(
            d.get("Connected") and str(d.get("Address", "")).upper() == self.address.upper()
            for d in state
        )

    async def async_log_bluez_state(self) -> None:
        """Log what BlueZ knows about the hood."""
        _LOGGER.info("%s: BlueZ devices: %s", self.name, await self.async_bluez_state())

    async def _check_bonded(self) -> None:
        """After a failed attempt in the window: did the hood pair meanwhile?"""
        state = await self.async_bluez_state()
        _LOGGER.info("%s: BlueZ devices: %s", self.name, state)
        if isinstance(state, list) and any(
            d.get("Paired") and str(d.get("Address", "")).upper() == self.address.upper()
            for d in state
        ):
            # The hood drops the link after pairing; reconnect soon with the bond.
            self._just_paired = True

    async def _start_agent(self) -> None:
        """Answer the hood's own pairing request, as a phone does."""
        if self._agent.active:
            return
        try:
            await self._agent.start()
        except BluezDeviceNotFound:
            _LOGGER.debug("%s: no local BlueZ; pairing via the proxy", self.name)
        except (BluezPairingError, OSError) as err:
            _LOGGER.warning("%s: could not register the pairing agent: %s", self.name, err)
        else:
            _LOGGER.info("%s: waiting for the hood to pair", self.name)

    async def _forget_bond(self) -> None:
        """Remove an old bond in BlueZ, so pairing in the window starts from scratch."""
        try:
            removed = await async_bluez_remove_bond(self.address)
        except (BluezPairingError, OSError) as err:
            _LOGGER.debug("%s: could not remove the old bond: %s", self.name, err)
            return
        if removed:
            _LOGGER.info("%s: removed the old Bluetooth bond", self.name)
            await self.async_log_bluez_state()
            await asyncio.sleep(REDISCOVER_DELAY)

    async def _pair(self, client: BleakClientWithServiceCache) -> None:
        """Try to bond with the hood. Failing is not fatal: see _connect."""
        _LOGGER.info("%s: pairing", self.name)
        # A local adapter: pair through BlueZ with our own agent, like Android does.
        try:
            async with asyncio.timeout(PAIR_TIMEOUT):
                await async_bluez_pair(self._ble_device.address)
        except BluezDeviceNotFound:
            _LOGGER.debug("%s: not on a local BlueZ adapter; pairing via the proxy", self.name)
        except (BluezPairingError, TimeoutError, OSError) as err:
            _LOGGER.warning(
                "%s: Bluetooth pairing failed (%s); trying to connect without",
                self.name,
                str(err) or type(err).__name__,
            )
            return
        else:
            _LOGGER.info("%s: paired through BlueZ", self.name)
            self._just_paired = True
            await self.async_log_bluez_state()
            return
        # An ESPHome proxy (or another backend): let it pair by itself.
        try:
            async with asyncio.timeout(PAIR_TIMEOUT):
                paired = await client.pair()
        except NotImplementedError:
            _LOGGER.info("%s: this adapter or proxy cannot pair; connecting without", self.name)
            return
        except (BleakError, TimeoutError) as err:
            _LOGGER.warning(
                "%s: Bluetooth pairing failed (%s); trying to connect without",
                self.name,
                str(err) or type(err).__name__,
            )
            return
        _LOGGER.info("%s: pairing result: %s", self.name, paired)

    async def _start_session(self, client: BleakClientWithServiceCache) -> None:
        """Read device info and configuration, subscribe and send the first keep-alive."""
        if not self.info:
            for key, uuid in DIS_CHARACTERISTICS.items():
                try:
                    async with asyncio.timeout(GATT_TIMEOUT):
                        value = await client.read_gatt_char(uuid)
                except (BleakError, TimeoutError):
                    continue
                text = bytes(value).split(b"\0", 1)[0].decode("utf-8", "replace").strip()
                if text:
                    self.info[key] = text

        async with asyncio.timeout(GATT_TIMEOUT):
            await client.start_notify(CHAR_LIVE_DATA, self._on_live_data)
        await self._write(Command.BT_KEEP_ALIVE, KEEP_ALIVE_TIMEOUT)
        async with asyncio.timeout(GATT_TIMEOUT):
            self.config = parse_config(await client.read_gatt_char(CHAR_CONFIG))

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
        if self._disconnected_at is None:
            self._disconnected_at = time.monotonic()
        if client is not None:
            with contextlib.suppress(BleakError):
                await client.disconnect()

    def _on_disconnect(self, _client: Any) -> None:
        _LOGGER.debug("%s: disconnected", self.name)
        if self._disconnected_at is None:
            self._disconnected_at = time.monotonic()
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
        async with self._lock, asyncio.timeout(GATT_TIMEOUT):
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
