# Changelog

All notable changes to Røros Hetta (Safera). Versions follow `custom_components/roros_hetta/manifest.json`.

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
