<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.png">
    <img src="docs/images/logo.png" alt="Røros Hetta for Home Assistant" width="520">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Dinnsen/ha-roros-hetta/releases"><img alt="Version" src="https://img.shields.io/github/v/release/Dinnsen/ha-roros-hetta?style=flat-square&label=version&color=F0703A"></a>
  <a href="https://github.com/Dinnsen/ha-roros-hetta/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/Dinnsen/ha-roros-hetta/total?style=flat-square&label=downloads&color=F0703A"></a>
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dinnsen&repository=ha-roros-hetta&category=integration"><img alt="Marketplace: custom" src="https://img.shields.io/badge/Marketplace-custom-41BDF5?style=flat-square&logo=homeassistant&logoColor=white"></a>
  <img alt="Home Assistant 2025.2+" src="https://img.shields.io/badge/Home%20Assistant-2025.2%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white">
  <img alt="Bluetooth: local push" src="https://img.shields.io/badge/Bluetooth-local%20push-2563EB?style=flat-square&logo=bluetooth&logoColor=white">
  <a href="https://github.com/Dinnsen/ha-roros-hetta/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dinnsen/ha-roros-hetta/tests.yml?branch=main&style=flat-square&label=tests"></a>
  <a href="LICENSE"><img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-97ca00?style=flat-square"></a>
  <a href="https://buymeacoffee.com/dinnsen"><img alt="Buy Me a Coffee" src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-ffdd00?style=flat-square&logo=buymeacoffee&logoColor=black"></a>
</p>

# Røros Hetta for Home Assistant

🇩🇰 [Læs på dansk](README.da.md)

**Røros Hetta (Safera)** brings your cooker hood into Home Assistant – locally, over
Bluetooth, with no cloud and no account. Set the fan step, turn the hood's automatic
mode on and off, dim the light and change its colour, see how dirty the grease filter
is, and use the hood's own sensor – temperature, humidity, air quality and cooking
activity – in your automations.

It is made for **Røros Hetta Sense** hoods, which are built on the **Safera** platform. A
hood or sensor of another make should work too if the Safera app can control it over
Bluetooth – see [Supported hoods](#supported-hoods).

> [!NOTE]
> Unofficial integration, not made by or affiliated with Røros Hetta or Safera.
> Neither offers a local API, and the Safera cloud cannot control the hood, so the
> integration speaks the same Bluetooth protocol as the Safera app. The protocol was
> worked out from the app for interoperability with your own hood. It may stop
> working if a firmware update changes it.

**Contents:** [Features](#features) · [Supported hoods](#supported-hoods) · [Requirements](#requirements) · [Installation](#installation) · [Setup](#setup) · [The phone app](#using-the-phone-app-too) · [Entities](#entities) · [Examples](#examples) · [How it works](#how-it-works) · [Limitations](#known-limitations) · [Troubleshooting](#troubleshooting) · [Removal](#removing-the-integration) · [Privacy](#privacy)

## Features

- **The fan, as a fan.** Every step the hood has – the number is read from the hood
  itself – as a percentage, plus the preset **auto**, where the hood's sensor runs
  the fan by itself. Off is off, exactly like the button in the app.
- **The light, dimmable.** Brightness is mapped onto the hood's light steps, so a
  scene or an adaptive-lighting automation simply works. Turned on without a
  brightness, it comes back on the step it had.
- **Light colour (warm–cold).** The colour slider from the app, 0–100 %.
- **Automatic modes.** *Automatic fan* and *Automatic light* as switches – the
  hood's own cooking detection, now usable from automations.
- **Filter status.** How dirty the grease filter is, in per cent, and a **Filter
  cleaned** button to reset it once it has been in the dishwasher.
- **The hood's sensor.** Temperature, humidity and air quality from the Safera sensor,
  and its cooking activity and alarm level – a far better "someone is cooking"
  signal than a power plug.
- **Stove guard.** Sensor state, pan and surface temperature and a *Fire warning*
  safety sensor, for hoods with Safera's stove guard.
- **Errors you can act on.** A *Hood error* problem sensor, with the motor, damper,
  power supply or lamp that failed.
- **Instant.** The hood pushes its state the moment it changes – from its own
  buttons, its automatic mode or the app – and Home Assistant shows it at once.
- **Finds itself.** Bluetooth discovery: the hood shows up under *Discovered* on its
  own, through the host's adapter or any ESPHome Bluetooth proxy.
- **Shares with the app.** One switch releases the Bluetooth connection so the phone
  app can connect, and Home Assistant takes it back by itself afterwards.
- **English and Danish**, light and dark brand images, and diagnostics with the raw
  data from the hood.

## Supported hoods

| Hood | Status |
| --- | --- |
| Røros Hetta Sense, Safera model IFU10CR-PRO | Tested |
| Other Røros Hetta Sense hoods | Should work |
| Hoods of other makes that the Safera app controls over Bluetooth | Unknown – please report |
| Safera Sense stove guards with Bluetooth (sensor values, no fan or light) | Should work |
| Safera air-quality sensors (a different data layout) | Not yet |

A hood with a Safera stove guard fitted to it is not enough: the Safera app has to control
the hood's fan and light. If it does, Home Assistant also finds the hood by itself. The
protocol was decoded from that app. Tell us how yours does with a
[hood report](https://github.com/Dinnsen/ha-roros-hetta/issues/new?template=hood_report.yml) –
with diagnostics, so the decoding can be checked against your firmware.

## Requirements

- Home Assistant **2025.2** or newer, with the **Bluetooth** integration.
- Bluetooth within reach of the hood: an adapter on the Home Assistant host, **or** an
  [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) with
  active connections (`active: true`) – an ESP32 near the kitchen is the most reliable.
- One free Bluetooth connection slot (the integration keeps one connection open).

## Installation

### With the Marketplace (recommended)

[![Open Røros Hetta in the Marketplace in your Home Assistant.](https://img.shields.io/badge/Open%20in-Marketplace-41BDF5?style=for-the-badge&logo=homeassistant&logoColor=white)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dinnsen&repository=ha-roros-hetta&category=integration)

1. Tap the button above, or go to **Settings → Marketplace → ⋮ → Custom repositories**
   and add `https://github.com/Dinnsen/ha-roros-hetta` as an **Integration**.
2. Search for **Røros Hetta** and tap **Download**.
3. Restart Home Assistant.

Before Home Assistant 2026.11 the Marketplace was called HACS: add the custom repository there in the same way.

### Manually

1. Download `roros_hetta.zip` from the latest [release](https://github.com/Dinnsen/ha-roros-hetta/releases).
2. Unpack it into `config/custom_components/roros_hetta/`.
3. Restart Home Assistant.

## Setup

[![Open your Home Assistant and add Røros Hetta.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=roros_hetta)

1. **Close the Safera app on your phone.** The hood accepts one Bluetooth connection
   at a time.
2. Go to **Settings → Devices & services**. The hood is listed under **Discovered** –
   tap **Add**. Or tap **Add integration**, choose **Røros Hetta (Safera)** and pick the
   hood from the list.
3. Give it a name if you like. The integration connects, reads how many fan and light
   steps your hood has, and creates the entities.
4. **Pair it.** The hood only talks to paired devices. Press the **OK button** on the
   hood's Safera sensor – it blinks blue and is open for pairing for 3 minutes – and then
   press **Pair with hood** on the device page. Home Assistant pairs and connects; this is
   needed only once. (While it waits, the *Bluetooth connection* switch shows
   `needs_pairing: true`. After the button press it pairs from scratch and tries every
   20 seconds for 3 minutes – it only pairs then, while the hood's window is open.)
5. **A Home Assistant restart needs nothing** with a local Bluetooth adapter: the connection
   is kept open while Home Assistant restarts, and taken over afterwards.
6. **If the connection is lost** (the host restarts, a power cut): a paired hood
   only lets the phones it knows back in, and Home Assistant is not one of them. Home
   Assistant then shows a repair notice, *press OK on the hood*. Press the OK button once:
   the integration sees the hood open for pairing and pairs and connects by itself, without
   the button. Note that this also happens when you press OK to pair a phone while Home
   Assistant is disconnected.

### Options

| Option | What it does | Default |
| --- | --- | --- |
| **Release time for the phone app** | How long the hood is released when the *Bluetooth connection* switch is turned off, before Home Assistant takes it back. `0` keeps it released until you turn the switch on again. | 10 min |

## Using the phone app too

Home Assistant keeps the connection to the hood open, so changes show at once – and
while it does, the Safera app cannot connect. Turn off the **Bluetooth connection**
switch (on the hood's device page) and open the app. After the release time (10
minutes by default) Home Assistant connects again by itself – or turn the switch on.

## Entities

The entity IDs depend on the name you gave the hood; find them on its device page.

| Entity | Type | Description |
| --- | --- | --- |
| *(the hood)* | `fan` | The extraction fan: steps as a percentage, off, and the preset `auto`. Attribute `step`. |
| **Light** | `light` | On, off and brightness over the hood's light steps. Attributes `step`, `step_count`. |
| **Light colour (warm–cold)** | `number` | 0 % warm … 100 % cold, like the slider in the app. |
| **Automatic fan** | `switch` | The hood runs the fan from its sensor. |
| **Automatic light** | `switch` | The hood turns the light on and off by itself. |
| **Bluetooth connection** | `switch` | Off releases the hood for the phone app. Attributes `connected`, `needs_pairing`, `last_error`. |
| **Filter cleaned** | `button` | Resets the grease-filter counter. |
| **Pair with hood** | `button` | Pairs right away, after the OK button on the sensor has opened the hood's pairing window. |
| **Filter dirtiness** | `sensor` (%) | How dirty the grease filter is. |
| **Fan step** / **Light step** | `sensor` | The current steps, handy for automations. |
| **Motor 1 speed** / **Motor 2 speed** | `sensor` | The motors' actual speed (motor 2 disabled by default). |
| **Temperature** / **Humidity** | `sensor` | From the hood's Safera sensor. |
| **Air quality index** | `sensor` | The sensor's air-quality index. |
| **Cooking activity** / **Alarm level** | `sensor` (%) | How much cooking the sensor sees, and the stove guard's alarm level. |
| **Pan temperature** / **Surface temperature** | `sensor` (°C) | The hottest pan and the hob surface. |
| **Sensor state** | `sensor` | The stove guard's state: idle, fire warning, stove switched off … |
| **Hood errors** | `sensor` | `ok`, or the failed parts (motor1, valve_motor, lamp …). |
| **Last update** | `sensor` | When the hood last sent data. |
| **Hood error** | `binary_sensor` | On when any part of the hood reports an error. |
| **Fire warning** | `binary_sensor` | On during a fire warning or fire alarm from the stove guard. |
| **After-ventilation** | `binary_sensor` | The hood ventilates after cooking. |
| **Connected** | `binary_sensor` | Whether Home Assistant is connected to the hood right now. |

Disabled by default, because not every Safera sensor has them: illuminance, CO₂, TVOC,
VOC (UBA), particle index, sound level and peak, stove power, battery, damper open,
AUX 1–3, signal strength and the raw error and status codes. Enable the ones your hood
reports on its device page.

## Examples

**Turn the fan up when the hood sees cooking:**

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.roros_hetta_cooking_activity   # your id
    above: 40
actions:
  - action: fan.set_percentage
    target:
      entity_id: fan.roros_hetta                     # your id
    data:
      percentage: 75
```

**Remind me to clean the grease filter:**

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.roros_hetta_filter_dirtiness
    above: 90
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: Cooker hood
      message: Time to clean the grease filter – then press "Filter cleaned".
```

**Warn everyone on a fire warning:**

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.roros_hetta_fire_warning
    to: "on"
actions:
  - action: notify.notify
    data:
      message: The stove guard reports a fire warning in the kitchen!
```

**Kitchen light scene:** add the hood's light to a scene with a brightness – it goes
to the nearest step.

## How it works

<img src="docs/images/how-it-works.png" alt="Cooker hood – Bluetooth LE – adapter or ESPHome proxy – Home Assistant" width="100%">

- The hood advertises the Safera service `0000F00D-1212-EFDE-1523-785FEF13D123`, which is
  how Home Assistant discovers it.
- The hood only answers **paired** devices: the integration pairs (bonds) once, while the
  OK button on the sensor has the pairing window open. Like with a phone, the hood starts
  the pairing itself: on a local adapter the integration makes BlueZ pairable and answers
  with its own short-lived pairing agent (only for the hood, only while pairing); an ESPHome
  proxy pairs by itself.
- The integration keeps **one connection open** and sends a keep-alive every 60 seconds,
  like the app. If the connection drops, it reconnects by itself (after 5 seconds, then
  backing off to 5 minutes).
- **Over a Home Assistant restart** a local adapter's connection stays open: BlueZ, which runs
  outside Home Assistant, owns it. Before stopping, the integration asks the hood to wait 10
  minutes for the next keep-alive instead of 2. An ESPHome proxy closes its connections when
  Home Assistant stops, so there the OK button is still needed.
- **Live data** arrives as notifications on `…BEEF…` – sensor values, the fan and light
  steps, the automatic modes, the filter and any errors.
- **Commands** are written to `…BABE…` as two little-endian 32-bit numbers: the command
  and its value.
- The **configuration** on `…DCBA…` is read once per connection, for the number of fan
  and light steps.

| Command | Code | Value |
| --- | --- | --- |
| Keep-alive | `0x1002` | `120` (seconds) |
| Fan step | `0x2001` | `0` = off, `1`…`n` |
| Automatic fan | `0x2004` | `0` / `1` |
| Light step | `0x2005` | `0` = off, `1`…`n` |
| Light colour | `0x2007` | `0`…`255` |
| Automatic light | `0x2008` | `0` / `1` |
| Filter cleaned | `0x2009` | `0` |

The decoder is in [`protocol.py`](custom_components/roros_hetta/protocol.py), free of
Home Assistant, with its own tests.

## Known limitations

- **One connection at a time.** While Home Assistant is connected, the Safera app
  cannot connect – use the *Bluetooth connection* switch. The hood can also stay taken for up
  to 10 minutes after Home Assistant has stopped.
- Only what the app itself uses is controlled. The firmware also knows stepless
  brightness, raw motor speed and a boost mode, but the app never sends them, so their
  values are unknown and they are left out.
- Light colour is shown as 0–100 % because the hood reports no colour temperature in
  kelvin.
- Safera's air-quality sensors use another data layout and are not supported yet.
- Hood settings (auto-mode limits, after-ventilation time, PIN lock …) are changed in
  the Safera app.

## Troubleshooting

- **The hood is not discovered:** check that it has power, that the Safera app is
  closed, and that an adapter or ESPHome proxy with **active** connections is in reach.
  In ESPHome, `bluetooth_proxy: active: true`.
- **Connected, but no values ("Pairing needed"):** the hood only answers paired devices.
  Press the OK button on its sensor and then **Pair with hood** within 3 minutes. If the
  hood's *Sensor Unit Lock* blocks new Bluetooth connections, turn that off in the Safera
  app first.
- **Unavailable or "Could not send the command":** the phone app may be connected, or
  the *Bluetooth connection* switch is off. The switch's `last_error` attribute shows
  why the last attempt failed.
- **Wrong values:** download the diagnostics (below) and open a
  [hood report](https://github.com/Dinnsen/ha-roros-hetta/issues/new?template=hood_report.yml).
- **Debug log:** go to the integration and choose **Enable debug logging**. Repeat the
  problem, then turn it off again to download the log.
- **Diagnostics:** choose **⋮ → Download diagnostics** on the device. It contains the raw
  data from the hood, the decoded values and the connection state – nothing personal.

## Removing the integration

1. Go to **Settings → Devices & services → Røros Hetta (Safera)** and choose **⋮ → Delete**.
   The Bluetooth connection is closed and the phone app can connect again.
2. Installed with the Marketplace: open **Røros Hetta** there and choose **⋮ → Remove**.
   Manually: delete the folder `config/custom_components/roros_hetta`.
3. Restart Home Assistant.

## Privacy

Everything stays in your home: the integration talks to the hood over Bluetooth only,
and sends nothing to the internet, to Røros Hetta or to Safera.

## Support

If you like the integration, you can [buy me a coffee](https://buymeacoffee.com/dinnsen).

## Licence

[MIT](LICENSE). Røros Hetta and Safera are trademarks of their owners; this project is
not affiliated with them, and their names are only used to say what it works with.
