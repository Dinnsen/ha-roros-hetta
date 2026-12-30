"""Pair through BlueZ with our own pairing agent.

The Safera app does not pair by itself: when the hood asks for encryption,
Android pairs on its own, confirming with its system agent. Home Assistant's
BlueZ has no agent registered, so a pairing started with no agent is refused
(org.bluez.Error.AuthenticationFailed). Here a temporary agent that answers like
Android does (DisplayYesNo, confirms by itself) is registered on our own D-Bus
connection, and Device1.Pair is called from that same connection, so BlueZ uses
this agent and no other. The agent only accepts requests for the hood's own
device path, and is removed again right after.

Only used for local adapters (BlueZ); a hood reached through an ESPHome proxy is
paired by the proxy itself.
"""

# Annotations must stay as written: dbus-fast reads the D-Bus signatures ("o",
# "u", ...) from them, so this module does not use `from __future__ import annotations`.
# ruff: noqa: F821

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)

try:
    from dbus_fast import BusType, DBusError, Message, MessageType, Variant
    from dbus_fast.aio import MessageBus
    from dbus_fast.service import ServiceInterface, method

    HAS_DBUS = True
except ImportError:  # not on Linux
    HAS_DBUS = False

BLUEZ = "org.bluez"
AGENT_PATH = "/io/github/dinnsen/roros_hetta/agent"
CAPABILITY = "DisplayYesNo"


class BluezDeviceNotFound(Exception):
    """The hood is not connected through a local BlueZ adapter."""


class BluezPairingError(Exception):
    """BlueZ refused or failed the pairing."""


if HAS_DBUS:

    class _Agent(ServiceInterface):
        """org.bluez.Agent1 that confirms pairing for one device only."""

        def __init__(self, address: str) -> None:
            super().__init__("org.bluez.Agent1")
            # The hood's device path on any adapter: /org/bluez/hciN/dev_CA_81_...
            self._suffix = "/dev_" + address.upper().replace(":", "_")

        def _check(self, device: str) -> None:
            if not device.upper().endswith(self._suffix.upper()):
                _LOGGER.debug("Rejecting pairing request from %s", device)
                raise DBusError("org.bluez.Error.Rejected", "Unknown device")

        @method()
        def Release(self):
            return None

        @method()
        def RequestPinCode(self, device: "o") -> "s":
            raise DBusError("org.bluez.Error.Rejected", "No PIN code")

        @method()
        def DisplayPinCode(self, device: "o", pincode: "s"):
            self._check(device)

        @method()
        def RequestPasskey(self, device: "o") -> "u":
            raise DBusError("org.bluez.Error.Rejected", "No passkey")

        @method()
        def DisplayPasskey(self, device: "o", passkey: "u", entered: "q"):
            self._check(device)

        @method()
        def RequestConfirmation(self, device: "o", passkey: "u"):
            self._check(device)
            _LOGGER.debug("Confirming pairing for %s", device)

        @method()
        def RequestAuthorization(self, device: "o"):
            self._check(device)
            _LOGGER.debug("Authorising pairing for %s", device)

        @method()
        def AuthorizeService(self, device: "o", uuid: "s"):
            self._check(device)

        @method()
        def Cancel(self):
            _LOGGER.debug("BlueZ cancelled the pairing request")


async def _call(
    bus: Any, path: str, interface: str, member: str, signature: str = "", body: Any = None
) -> Any:
    reply = await bus.call(
        Message(
            destination=BLUEZ,
            path=path,
            interface=interface,
            member=member,
            signature=signature,
            body=body or [],
        )
    )
    if reply.message_type == MessageType.ERROR:
        raise BluezPairingError(
            f"{reply.error_name}: {reply.body[0] if reply.body else ''}".strip()
        )
    return reply.body


async def _find_device(bus: Any, address: str) -> tuple[str, bool]:
    """Return the BlueZ object path of the connected device and whether it is paired."""
    body = await _call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
    found: list[tuple[str, bool, bool]] = []
    for path, interfaces in body[0].items():
        props = interfaces.get("org.bluez.Device1")
        if not props:
            continue
        if str(props["Address"].value).upper() != address.upper():
            continue
        connected = bool(props.get("Connected") and props["Connected"].value)
        paired = bool(props.get("Paired") and props["Paired"].value)
        found.append((path, connected, paired))
    for path, connected, paired in found:
        if connected:
            return path, paired
    raise BluezDeviceNotFound(address)


_SNAPSHOT_PROPS = (
    "Address",
    "AddressType",
    "Name",
    "Alias",
    "Paired",
    "Bonded",
    "Trusted",
    "Connected",
    "ServicesResolved",
    "RSSI",
    "UUIDs",
)


async def async_bluez_snapshot(address: str, service_uuid: str) -> list[dict[str, Any]]:
    """Describe what BlueZ knows about the hood, for diagnostics.

    Lists only the hood: BlueZ devices with the hood's address or that advertise
    its service (a hood that moved to its identity address after pairing still
    advertises it). Other devices on the host, such as phones or watches, are
    never included.
    """
    if not HAS_DBUS:
        return []
    bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=False).connect()
    try:
        body = await _call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
    finally:
        bus.disconnect()
    return select_hood_devices(body[0], address, service_uuid)


def select_hood_devices(
    objects: dict[str, dict[str, dict[str, Any]]], address: str, service_uuid: str
) -> list[dict[str, Any]]:
    """Keep the BlueZ devices that are the hood, from GetManagedObjects' result.

    A device is kept when it has the hood's address or advertises the hood's
    service UUID; anything else (paired or not) is left out.
    """
    devices: list[dict[str, Any]] = []
    for path, interfaces in objects.items():
        props = interfaces.get("org.bluez.Device1")
        if not props:
            continue
        values = {key: _value(props[key]) for key in _SNAPSHOT_PROPS if key in props}
        uuids = [str(uuid).lower() for uuid in values.get("UUIDs", [])]
        if (
            str(values.get("Address", "")).upper() != address.upper()
            and service_uuid.lower() not in uuids
        ):
            continue
        values["UUIDs"] = uuids
        values["path"] = path
        devices.append(values)
    return devices


def _value(prop: Any) -> Any:
    """Return a D-Bus variant's value (or the plain value)."""
    return getattr(prop, "value", prop)


async def async_bluez_remove_bond(address: str) -> bool:
    """Forget the device in BlueZ (bond included) on every local adapter.

    Returns True when a paired device was removed. A bond the hood itself did not
    keep makes BlueZ abort every connection, so a new pairing starts from scratch.
    """
    if not HAS_DBUS:
        return False
    bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=False).connect()
    removed = False
    try:
        body = await _call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
        for path, interfaces in body[0].items():
            props = interfaces.get("org.bluez.Device1")
            if not props or str(props["Address"].value).upper() != address.upper():
                continue
            if not (props.get("Paired") and props["Paired"].value):
                continue
            _LOGGER.debug("Removing the BlueZ bond for %s", path)
            await _call(
                bus, props["Adapter"].value, "org.bluez.Adapter1", "RemoveDevice", "o", [path]
            )
            removed = True
    finally:
        bus.disconnect()
    return removed


async def async_bluez_disconnect(address: str) -> bool:
    """Close a connection BlueZ still holds to the device, on any local adapter.

    Returns True when there was one. The bond is left as it is.
    """
    if not HAS_DBUS:
        return False
    bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=False).connect()
    try:
        device_path, _ = await _find_device(bus, address)
        await _call(bus, device_path, "org.bluez.Device1", "Disconnect")
    except BluezDeviceNotFound:
        return False
    finally:
        bus.disconnect()
    return True


def release_bluez_link(client: Any) -> bool:
    """Let go of a connected client without closing its connection.

    BlueZ owns the connection and runs outside Home Assistant, so a connection
    nobody closes lives on while Home Assistant restarts, and bleak takes over a
    device that is already connected. bleak has no call for this: disconnecting
    closes the connection, and so does its monitor task when the event loop ends.

    Returns False, with nothing changed, when the client does not use a local
    adapter or bleak does not look as expected; then disconnect as usual.
    """
    backend = getattr(client, "_backend", None)
    path = getattr(backend, "_device_path", None)
    bus = getattr(backend, "_bus", None)
    monitor = getattr(backend, "_disconnect_monitor_event", None)
    cleanup = getattr(backend, "_cleanup_all", None)
    if (
        not isinstance(path, str)
        or not path.startswith("/org/bluez/")
        or bus is None
        or not hasattr(monitor, "set")
        or not callable(cleanup)
        or not hasattr(backend, "_is_connected")
    ):
        return False
    monitor.set()
    backend._disconnect_monitor_event = None
    cleanup()
    backend._is_connected = False
    backend._bus = None
    # Also ends the notifications BlueZ keeps for this D-Bus connection.
    bus.disconnect()
    return True


async def async_bluez_pair(address: str) -> bool:
    """Pair the connected device through BlueZ with a temporary agent.

    Returns True when paired (or already paired). Raises BluezDeviceNotFound when
    the device is not connected through a local adapter, BluezPairingError when
    BlueZ refuses the pairing.
    """
    if not HAS_DBUS:
        raise BluezDeviceNotFound(address)
    bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=False).connect()
    try:
        device_path, paired = await _find_device(bus, address)
        if paired:
            _LOGGER.debug("%s is already paired in BlueZ", address)
            return True
        bus.export(AGENT_PATH, _Agent(address))
        await _call(
            bus,
            "/org/bluez",
            "org.bluez.AgentManager1",
            "RegisterAgent",
            "os",
            [AGENT_PATH, CAPABILITY],
        )
        try:
            _LOGGER.debug("Pairing %s through BlueZ (%s agent)", device_path, CAPABILITY)
            await _call(bus, device_path, "org.bluez.Device1", "Pair")
            # Keep the bond and let the hood reconnect without asking again.
            await _call(
                bus,
                device_path,
                "org.freedesktop.DBus.Properties",
                "Set",
                "ssv",
                ["org.bluez.Device1", "Trusted", Variant("b", True)],
            )
        finally:
            try:
                await _call(
                    bus,
                    "/org/bluez",
                    "org.bluez.AgentManager1",
                    "UnregisterAgent",
                    "o",
                    [AGENT_PATH],
                )
            except BluezPairingError as err:
                _LOGGER.debug("Could not unregister the pairing agent: %s", err)
            bus.unexport(AGENT_PATH)
        return True
    finally:
        bus.disconnect()


class BluezPairingSession:
    """Let the hood pair the way it does with a phone.

    The Safera app never pairs: when the hood asks for encryption, Android
    pairs by itself with its default agent. While a session is active, our agent
    is BlueZ's default agent and the adapters are pairable, so BlueZ answers the
    hood's own security request instead of rejecting it. The agent only accepts
    the hood. Stopping restores the adapters' pairable setting.
    """

    def __init__(self, address: str) -> None:
        """Initialise."""
        self._address = address
        self._bus: Any = None
        self._restore: dict[str, bool] = {}

    @property
    def active(self) -> bool:
        """Return True while the agent is registered."""
        return self._bus is not None

    async def start(self) -> None:
        """Register the agent as default agent and make the adapters pairable.

        Raises BluezDeviceNotFound when BlueZ is not available.
        """
        if self._bus is not None:
            return
        if not HAS_DBUS:
            raise BluezDeviceNotFound(self._address)
        try:
            bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=False).connect()
        except OSError as err:
            raise BluezDeviceNotFound(self._address) from err
        try:
            bus.export(AGENT_PATH, _Agent(self._address))
            await _call(
                bus,
                "/org/bluez",
                "org.bluez.AgentManager1",
                "RegisterAgent",
                "os",
                [AGENT_PATH, CAPABILITY],
            )
            await _call(
                bus,
                "/org/bluez",
                "org.bluez.AgentManager1",
                "RequestDefaultAgent",
                "o",
                [AGENT_PATH],
            )
            body = await _call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
            for path, interfaces in body[0].items():
                props = interfaces.get("org.bluez.Adapter1")
                if not props:
                    continue
                pairable = bool(props.get("Pairable") and props["Pairable"].value)
                if not pairable:
                    await _set_bool(bus, path, "org.bluez.Adapter1", "Pairable", True)
                    self._restore[path] = False
                _LOGGER.debug("%s pairable (was %s)", path, pairable)
        except BaseException:
            self._bus = bus
            await self.stop()
            raise
        self._bus = bus
        _LOGGER.debug("Pairing agent registered as default agent (%s)", CAPABILITY)

    async def stop(self) -> None:
        """Remove the agent and restore the adapters."""
        bus, self._bus = self._bus, None
        if bus is None:
            return
        restore, self._restore = self._restore, {}
        try:
            for path, value in restore.items():
                try:
                    await _set_bool(bus, path, "org.bluez.Adapter1", "Pairable", value)
                except BluezPairingError as err:
                    _LOGGER.debug("Could not restore Pairable on %s: %s", path, err)
            try:
                await _call(
                    bus,
                    "/org/bluez",
                    "org.bluez.AgentManager1",
                    "UnregisterAgent",
                    "o",
                    [AGENT_PATH],
                )
            except BluezPairingError as err:
                _LOGGER.debug("Could not unregister the pairing agent: %s", err)
            bus.unexport(AGENT_PATH)
        finally:
            bus.disconnect()
        _LOGGER.debug("Pairing agent removed")


async def _set_bool(bus: Any, path: str, interface: str, name: str, value: bool) -> None:
    await _call(
        bus,
        path,
        "org.freedesktop.DBus.Properties",
        "Set",
        "ssv",
        [interface, name, Variant("b", value)],
    )
