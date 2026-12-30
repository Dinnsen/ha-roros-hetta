# Changelog

All notable changes to Røros Hetta (Safera). Versions follow `custom_components/roros_hetta/manifest.json`.

## [0.2.1] - 2026-12-30

### Fixed
- **Privacy:** the BlueZ state in the diagnostics and in the log listed every paired Bluetooth device on the host (with address, name and alias), not only the hood. It now lists only devices with the hood's address or its service UUID.

## [0.2.0] - 2026-12-16

### Added
- **No OK button after a Home Assistant restart.** A paired hood ignores Home Assistant until its OK button is pressed, so every restart ended with the hood unavailable. With a local Bluetooth adapter the connection now stays open while Home Assistant restarts (or the integration is reloaded), and Home Assistant takes it over again. If the connection cannot be kept, everything works as before: the repair notice, the OK button and **Pair with hood**.
- Diagnostics show `link_taken_over`: whether the connection was taken over or made anew.
- Categories, so the Marketplace lists the integration under cooking appliances and ventilation.

### Changed
- The README says which hoods are tested and which should work.

### Notes
- Press OK once more after the restart that installs this version: the old version still closes the connection.
- The connection is still lost when the host restarts, at a power cut, and through an ESPHome proxy.
- Before stopping, the hood is asked to wait 10 minutes for Home Assistant. Until then the phone app cannot connect.

## [0.2.0b1] - 2026-12-16

### Added
- **No OK button after a Home Assistant restart.** A paired hood ignores Home Assistant until its OK button is pressed, so every restart ended with the hood unavailable. With a local Bluetooth adapter the connection now stays open while Home Assistant restarts (or the integration is reloaded), and Home Assistant takes it over again. If the connection cannot be kept, everything works as before: the repair notice, the OK button and **Pair with hood**.
- Diagnostics show `link_taken_over`: whether the connection was taken over or made anew.

### Notes
- The connection is still lost when the host restarts, at a power cut, and through an ESPHome proxy.
- Before stopping, the hood is asked to wait 10 minutes for Home Assistant. Until then the phone app cannot connect.

## [0.1.9] - 2026-11-27

### Fixed
- The *press OK on the hood* repair notice now also appears after a Home Assistant restart, when the hood advertises as paired and Home Assistant could not connect for 2 minutes.

## [0.1.8] - 2026-11-26

### Added
- **Pairs by itself when the OK button is pressed.** A paired hood only lets the phones it knows connect again, and not Home Assistant. Once paired, the hood advertises as non-discoverable; pressing its OK button makes it discoverable for 3 minutes. The integration watches for that and, when it is not connected, pairs and connects right away, without **Pair with hood**.
- A repair notice, *press OK on the hood*, when a paired hood has been out of reach for 2 minutes. It goes away by itself once connected.
- The *Bluetooth connection* switch shows the advertised pairing mode (`hood_pairing_mode`).

## [0.1.7] - 2026-11-26

### Fixed
- A failed connection attempt before a successful one left a "disconnected" signal behind, so the integration closed the good connection again a few seconds later.

## [0.1.6] - 2026-11-25

### Changed
- **Pairing works like with a phone.** The Safera app never pairs: the hood asks for encryption and the phone answers. The integration no longer starts the pairing itself (the hood did not keep that bond). During the pairing window it makes the local adapters pairable and registers its agent as BlueZ's default agent, so BlueZ answers the hood's own request. The agent only accepts the hood, and the adapters' setting is restored afterwards.

## [0.1.5] - 2026-11-25

### Fixed
- **Pair with hood** removed a bond made in the pairing window again at the next attempt. The old bond is now removed only once, at the button press.
- When the hood drops the link right after pairing, the integration reconnects after 2 seconds with the new bond, instead of waiting 20 seconds.

### Added
- Diagnostics (and the debug log while pairing) show what BlueZ knows about the hood: its addresses, address type, and whether it is paired, bonded and connected.

## [0.1.4] - 2026-11-25

### Fixed
- Pairing outside the hood's pairing window left a bond in BlueZ that the hood had not kept, so every connection was aborted at once (`le-connection-abort-by-local`). **Pair with hood** now removes the old bond and pairs from scratch, and the integration only pairs during the 3 minutes after the button press, while the hood's window is open.
- No longer uses the deprecated `device_registry.async_get_device`.

## [0.1.3] - 2026-11-25

### Fixed
- Pairing on a local Bluetooth adapter failed at once with `AuthenticationFailed`, because Home Assistant's BlueZ has no pairing agent. The integration now pairs through BlueZ with its own pairing agent that confirms like Android does (DisplayYesNo). The agent only answers for the hood and is removed right after pairing. The hood is also marked as trusted, so it reconnects without asking again. ESPHome proxies still pair by themselves.

## [0.1.2] - 2026-11-25

### Fixed
- When Bluetooth pairing is refused, the integration still connects while the pairing window is open (hoods that remember the connecting device rather than bond with it), and logs why pairing failed.
- Tries every 20 seconds while waiting for pairing, so several attempts fall inside the hood's 3-minute window.

## [0.1.1] - 2026-11-25

### Added
- **Pairing.** The hood only answers paired devices. When it does not answer, the integration now pairs with it (bonding), and the new **Pair with hood** button pairs right away after the OK button on the hood's sensor has opened its 3-minute pairing window.
- The *Bluetooth connection* switch shows `needs_pairing`.

### Fixed
- A hood that did not answer could leave the connection hanging forever. Every Bluetooth request now has a timeout, and the integration retries.
- Uses `UnitOfRatio` for ppm and ppb on Home Assistant 2026.8 and newer (removes two deprecation warnings).

## [0.1.0] - 2026-11-25

### Added
- First version: Røros Hetta and other Safera cooker hoods and sensors in Home Assistant, locally over Bluetooth.
- Found automatically by Bluetooth discovery (adapter or ESPHome Bluetooth proxy).
- **Fan** with the hood's own number of steps, off and preset *auto*.
- **Light** with brightness mapped onto the hood's light steps, and **Light colour (warm–cold)**.
- **Automatic fan** and **Automatic light** switches, and the **Filter cleaned** button.
- Sensors for filter dirtiness, fan and light step, motor speed, hood errors, temperature, humidity, air quality, cooking activity, alarm level, pan and surface temperature, and the stove-guard state. CO₂, TVOC, VOC, particles, sound, stove power, battery and error codes are there but disabled by default.
- Binary sensors for hood errors, fire warning, damper, after-ventilation and AUX outputs.
- A persistent connection with keep-alive and automatic reconnect, and the **Bluetooth connection** switch that releases the hood for the phone app (reconnects after 10 minutes by default).
- Diagnostics with the raw data from the hood.
- English and Danish.

### Notes
- The protocol was decoded from the Safera app (v1.10.6). Please report your hood model with diagnostics, so the list of tested models grows.
