# homeassistant-vaillant-ebus

Open hardware and ESPHome configurations to connect Vaillant heating systems (heat pumps, boilers,
sensoCOMFORT controllers) to [Home Assistant](https://www.home-assistant.io/) locally over the
**eBUS**, without the cloud.

The main part is **eBUS-C6**, a small board that combines an isolated eBUS interface and an
ESP32-C6 module: power and flashing over USB-C, two wires to the eBUS, and it runs
[ESPHome](https://esphome.io/) with the native
[CommunityFirmware/esphome-ebus](https://github.com/CommunityFirmware/esphome-ebus) component.

| Top | Bottom | 3D |
| --- | --- | --- |
| ![Top side](hardware/images/top.png) | ![Bottom side](hardware/images/bottom.png) | ![3D view](hardware/images/3d.png) |

> **Status:** the eBUS-C6 v2.2 design is complete (DRC/ERC clean, all parts available as JLCPCB
> Economic PCBA) but has **not been manufactured or tested in hardware yet**. Treat it as an
> untested prototype. Feedback and test reports are welcome.

## Why

Ready-made eBUS adapters (ebusd.eu Adapter Shield/Stick, esp-ebus, xyzroe eBus-TTL, …) are often out of
stock. eBUS-C6 is a self-contained design that JLCPCB can assemble completely, based on the proven
[xyzroe eBus-TTL adapter](https://github.com/xyzroe/eBus-TTL-adapter) circuit.

## Features

- ESP32-C6-WROOM-1-N8 on the board (Wi-Fi 6, BLE, Thread/Zigbee, 8 MB flash), 32 × 80.8 mm, 4 × M3
- eBUS side powered from the bus, polarity does not matter, galvanically isolated by optocouplers
- **Fail-safe TX:** the bus stays free while the ESP is unpowered, booting or not transmitting
  (the original v1 adapter blocks the bus in that case)
- USB-C for power, flashing and logs; RESET/BOOT buttons, status/RX/TX LEDs
- Optional I²C header for sensors, 9 labelled test pads for bring-up
- Fully script-generated KiCad 10 project, Gerber/BOM/CPL ready for JLCPCB, tests for the netlist and exports

## Repository layout

| Path | Content |
| --- | --- |
| [hardware/](hardware/README.md) | eBUS-C6 v2.2 board: documentation, bring-up, ordering, KiCad project, generator scripts, tests |
| [hardware/manufacturing/](hardware/manufacturing/) | Gerber ZIP, JLCPCB BOM/CPL, check reports, prompt for a browser agent to fill in the JLCPCB order |
| [hardware/spec.md](hardware/spec.md) | design specification |
| [hardware/changes-v2.1.md](hardware/changes-v2.1.md), [changes-v2.2.md](hardware/changes-v2.2.md) | change reports with calculations |
| [esphome/](esphome/) | ESPHome configurations (see below) |
| [docs/v1/](docs/v1/README.md) | original xyzroe eBus-TTL adapter (v1): ESP32 DevKit wiring and bring-up, JLCPCB BOM/CPL with LCSC numbers and part substitutions, Gerber, perfboard layout |

## ESPHome configurations

| File | Hardware | Approach |
| --- | --- | --- |
| [esphome/ebus-v2.yaml](esphome/ebus-v2.yaml) | eBUS-C6 v2.2 | native eBUS in ESPHome (esphome-ebus), reads the VRC 720 controller and energy statistics; TX inverted (fail-safe) |
| [esphome/ebus-native.yaml](esphome/ebus-native.yaml) | ESP32 DevKit + xyzroe adapter | same native approach for the v1 adapter |
| [esphome/ebus-adapter.yaml](esphome/ebus-adapter.yaml) | ESP32 DevKit + xyzroe adapter | UART ↔ TCP bridge (port 9999) for [ebusd](https://github.com/john30/ebusd) / the ebusd Home Assistant app with MQTT discovery |

All configurations use `!secret` for Wi-Fi, API key and OTA password; put these into your own
`secrets.yaml`. Start with `listen_only: true`, check the bus participants in the log, pick a free
initiator address and only then allow transmitting.

## Getting started

1. Read [hardware/README.md](hardware/README.md) (key data, pinout, fail-safe TX, bring-up).
2. Order the board at JLCPCB with the files in [hardware/manufacturing/](hardware/manufacturing/)
   (settings in the hardware README, or use the
   [browser-agent prompt](hardware/manufacturing/jlcpcb-prompt.md)).
3. Flash [esphome/ebus-v2.yaml](esphome/ebus-v2.yaml) over USB-C, follow the bring-up steps, then
   connect the two eBUS wires to your controller or heat pump.

> **Safety:** the eBUS terminals are inside the heating appliance. Work only with the appliance
> switched off and disconnected from mains, and follow the manufacturer's instructions. Connecting
> faulty hardware to the eBUS can disturb the communication between controller and heat pump.

## License

The eBUS circuit is derived from the [xyzroe eBus-TTL adapter](https://github.com/xyzroe/eBus-TTL-adapter)
(© xyzroe, CC BY-NC-SA 4.0). Everything in this repository (hardware, documentation, scripts and
configurations) is licensed under
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/),
see [LICENSE](LICENSE). Non-commercial use only.

Vaillant, sensoCOMFORT and other product names are trademarks of their respective owners. This project
is not affiliated with or endorsed by Vaillant.
