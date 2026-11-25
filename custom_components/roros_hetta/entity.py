"""Base entity for Røros Hetta."""

from __future__ import annotations

from bleak.exc import BleakError

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription

from . import RorosHettaConfigEntry
from .const import DOMAIN, MANUFACTURER
from .device import SaferaHoodDevice
from .protocol import Command, LiveData


class RorosHettaEntity(Entity):
    """Common behaviour: device info, availability and push updates."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    #: Entities that only need the connection (not live data) set this to False.
    _requires_live_data = True

    def __init__(self, entry: RorosHettaConfigEntry, description: EntityDescription) -> None:
        """Initialise."""
        self.entry = entry
        self.device: SaferaHoodDevice = entry.runtime_data.device
        self.entity_description = description
        self._attr_unique_id = f"{self.device.address}_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info (filled in from the Device Information Service)."""
        info = self.device.info
        return DeviceInfo(
            identifiers={(DOMAIN, self.device.address)},
            connections={(CONNECTION_BLUETOOTH, self.device.address)},
            name=self.entry.title,
            manufacturer=info.get("manufacturer") or MANUFACTURER,
            model=info.get("model") or "Safera sensor",
            serial_number=info.get("serial_number"),
            sw_version=info.get("firmware") or info.get("software"),
            hw_version=info.get("hardware"),
        )

    @property
    def live(self) -> LiveData | None:
        """Latest live data."""
        return self.device.live

    @property
    def available(self) -> bool:
        """Available while connected and (if needed) with live data."""
        if not self._requires_live_data:
            return True
        return self.device.connected and self.device.live is not None

    async def async_added_to_hass(self) -> None:
        """Subscribe to updates."""
        self.async_on_remove(self.device.add_listener(self.async_write_ha_state))

    async def _send(self, command: Command, argument: int = 0) -> None:
        """Send a command and turn connection problems into a user facing error."""
        try:
            await self.device.send(command, argument)
        except (BleakError, TimeoutError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err) or type(err).__name__},
            ) from err
