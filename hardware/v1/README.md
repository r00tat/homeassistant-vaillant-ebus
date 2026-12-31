# v1: xyzroe eBus-TTL adapter with an ESP32 DevKit

v1 is not a design of this repository. It is the
[xyzroe eBus-TTL-adapter](https://github.com/xyzroe/eBus-TTL-adapter) Rev. 1.0 (© xyzroe,
CC BY-NC-SA 4.0), connected to a separate ESP32 DevKit. Schematic:
[images/xyzroe-ebus-ttl-schematic.png](images/xyzroe-ebus-ttl-schematic.png). The eBUS front end of
the [v2 board](../v2/README.md) is derived from it.

This page collects notes for building and running v1: through-hole (THT) replacements for the
original SMD parts, a perfboard layout, wiring to an ESP32, firmware and bring-up. Ordering the
original SMD board assembled at JLCPCB (Gerber, BOM/CPL with LCSC numbers, parts JLC substitutes) is
described in [ordering.md](ordering.md).

![xyzroe eBus-TTL board, top and bottom](images/pcb-view.png)

[images/pcb-view.svg](images/pcb-view.svg), rendered with [scripts/render_pcb.py](scripts/render_pcb.py)
from the iBOM data of the xyzroe project.

| Path | Content |
| --- | --- |
| [ordering.md](ordering.md) | ordering the SMD board at JLCPCB, part substitutions, browser-agent prompt |
| [manufacturing/](manufacturing/) | xyzroe Gerber v0.3 (cleaned), BOM/CPL (generic and JLCPCB format) |
| [images/](images/) | xyzroe schematic, board render, perfboard layout |
| [scripts/](scripts/) | `make_pcba_files.py` (BOM/CPL), `render_pcb.py` (board render), `perfboard.py` (perfboard layout) |

All files here are derived from the xyzroe design and licensed under CC BY-NC-SA 4.0. The
JLCPCB-assembled board has been tested with an ESP32-C6 (see [Field test](#field-test)); the perfboard
version has not been built.

> **Warning:** on v1 the bus is pulled to logical 0 and blocked whenever the TX LED of optocoupler U1
> is off, i.e. when the ESP is unpowered, booting, or TX is not connected. See
> [Bring-up](#bring-up). A [1 kΩ resistor](#keep-the-bus-free-during-reset) helps while the ESP is
> powered. v2 fixes this with a fail-safe TX stage.

## How it works

- The **bus side (GND\*)** is powered from the eBUS itself: rectifier D1 (polarity-independent),
  24 V Zener VD1 as overvoltage protection, Q2 + VD3 as a simple ~6.8 V regulator for the comparator.
- **Receive:** comparator Y1/1 compares the bus voltage (divider R1/R3) with a reference →
  Y1/2 → optocoupler U2 → RX.
- **Transmit:** TX → optocoupler U1 → comparator → Q1 pulls the bus down via VD2 (7.5 V).
- The **ESP side (GND)** is galvanically isolated via U1/U2. No trimmer needed.

## Parts list

| Ref | Original (SMD) | THT replacement | Qty |
| --- | --- | --- | --- |
| X1 | screw terminal 5.08 mm 2-pin | screw terminal 5.08 mm 2-pin | 1 |
| D1 | ABS10 (bridge rectifier) | DB107 / W04M (or 4× 1N4007) | 1 |
| VD1 | SZMMSZ24T1G (Zener 24 V) | BZX85C24 or 1N4749A (Zener 24 V, 1.3 W) | 1 |
| VD2, VD3 | PDZ7.5B (Zener 7.5 V) | BZX55C7V5 / ZPD7.5 (0.5 W) | 2 |
| Q1, Q2 | BC817 | BC337-40 (or BC547B) | 2 |
| Y1 | LM2903 | LM393N (DIP-8) + IC socket | 1 |
| U1, U2 | LTV357T | PC817 (DIP-4) | 2 |
| C1 | 470 nF | 470 nF ceramic/film | 1 |
| C2 | 100 nF | 100 nF ceramic | 1 |
| R2 | 1 kΩ | 1 kΩ | 1 |
| R4, R10 | 2.2 kΩ | 2.2 kΩ | 2 |
| R11 | 10 kΩ | 10 kΩ | 1 |
| R1 | 20 kΩ | 20 kΩ | 1 |
| R3, R5 | 51 kΩ | 51 kΩ | 2 |
| R7, R8 | 100 kΩ | 100 kΩ | 2 |
| R6 | 360 kΩ | 360 kΩ | 1 |
| R9 | 1.5 MΩ | 1.5 MΩ | 1 |
| R12, R13, R14 | 270 Ω | 270 Ω | 3 |
| LED TX/RX | red/green | LED 3 mm red + green (optional) | 2 |
| — | — | perfboard, pin header, Dupont wires | – |

Resistors: metal film 1 %, 0.25 W. Total cost roughly EUR 5–10.

## Board

- **Perfboard:** no PCB needs to be made. 2.54 mm dot grid, e.g. 50×70 mm or 100×100 mm (EUR 2–5).
  The circuit fits well on about 5×7 cm. Keep the bus side (GND\*) and the ESP side (GND) physically
  apart; the PC817s sit on the boundary. Layout: see [Perfboard layout](#perfboard-layout).
- **Manufactured board:** the original Gerber files
  ([manufacturing/ebus-ttl-gerber-v0.3.zip](manufacturing/ebus-ttl-gerber-v0.3.zip)) are **SMD**
  (mostly 0603/0805, SOIC-8, SOP-4, SOT-23). You can either
  - order the bare PCB only (e.g. JLCPCB/PCBWay, 5 pcs ~USD 2 + shipping, 1–2 weeks, or Aisler in
    Germany, no customs, ~EUR 10–20) and solder the SMD parts yourself (0603 by hand is fiddly),
  - or order it **assembled at JLCPCB** with the BOM/CPL in [manufacturing/](manufacturing/), see
    [ordering.md](ordering.md) (estimated ~USD 25–40 incl. shipping, plus import VAT/customs,
    ~2 weeks). Cost-wise you are then close to a ready-made adapter.

## Perfboard layout

> Generated and checked by a script, but **not built yet**. Verify against the
> [schematic](images/xyzroe-ebus-ttl-schematic.png) before soldering.

![Perfboard layout](images/perfboard.png)

[images/perfboard.svg](images/perfboard.svg), generated with [scripts/perfboard.py](scripts/perfboard.py):
27 × 19 holes (68 × 48 mm, fits on 70 × 50 mm), viewed from the **component side**.

- Coloured lines are connections on the **solder side** (silver wire or solder bridges), seen through
  the board. On the solder side everything is **mirrored**, i.e. left and right are swapped.
- **3 dashed lines** are insulated jumper wires on the component side (IN2P, VCC, GNDB).
- The script checks that no trace crosses another or touches a foreign pin. Columns 18–19 stay free as
  an isolation gap between the eBUS side (left, GND\*) and the ESP side (right, GND). Only the PC817s
  bridge this boundary.
- Orientation:
  - LM393: notch on the left, pin 1 at the bottom left.
  - PC817: pin names A/K/C/E are shown in the layout. U1 is rotated by 180°, its pin 1 (A) is at the
    top right.
  - BC337: pins C-B-E from left to right.
  - Zener diodes: the black ring marks the cathode.
  - LEDs: the short leg is the cathode (K).
- DB107: align the pins (+, −, ~) according to the marking on the part. The pitch in the layout
  (7.62 × 5.08 mm) is assumed; bend the legs to fit if needed.
- R9 and R10 have only 5.08 mm spacing; mount them upright.
- The ESP header X2 on the perfboard has the order RX, 3V3, TX, GND (top to bottom), which differs from
  the xyzroe board.

## Connecting to an ESP32-WROOM DevKit

Pin order of the 4-pin header (X2) on the xyzroe board: 1 GND, 2 RX, 3 TX, 4 +V.

With the ESPHome configurations in [esphome/](../../esphome/)
([ebus-adapter.yaml](../../esphome/ebus-adapter.yaml),
[ebus-native.yaml](../../esphome/ebus-native.yaml)), UART2 is used:

| X2 (adapter) | ESP32 (ESPHome) | ESP32 (ebusd-esp firmware) | Note |
| --- | --- | --- | --- |
| GND | GND | GND | |
| RX | GPIO16 | GPIO3 (RX0) | ebusd-esp default "Adapter 3.1 RX+TX = GPIO3+1" |
| TX | GPIO17 | GPIO1 (TX0) | **always connect**: an open TX blocks the bus (see bring-up) |
| 3V3 / +V | **3V3** | **3V3** | **not** 5 V: otherwise R11 pulls RX to 5 V and endangers the ESP |

- UART2 (GPIO16/17) avoids boot log garbage on the bus and a clash with the USB-serial chip.
- With ebusd-esp on GPIO1/3: on the DevKit these pins are also wired to the USB-serial chip.
  Unplug the adapter for flashing. In operation, power the ESP from a USB power supply, not from a PC.
  If the USB chip disturbs RX, you can choose a different pin mode on the firmware's `/pins` page.
- **Possible contention on RX (GPIO3):** on the DevKit the USB-serial chip (CP2102/CH340) drives its
  TX output onto GPIO3. As long as the chip is powered, the PC817 has to pull against it. Whether there
  is a series resistor in between depends on the board and has not been checked. If RX delivers no
  data: measure (scope/logic analyzer), use UART2, or switch to an ESP32-C3 SuperMini (native USB, no
  converter chip on the UART pins) with ebusd-esp32.
- **Edge rate:** with R11 = 10 kΩ the PC817 turns off slowly (a few 10 µs). At 2400 baud (417 µs/bit)
  this is not critical; the original (LTV357T, same class) works like this. Optionally use
  R11 = 4.7 kΩ for steeper edges.
- **No filtering in the signal path:** C1 (470 nF) only supports the comparator supply, C2 (100 nF)
  filters the reference voltage. This is intended. The problem described in ebusd discussion #978
  (capacitor on the RX pin of an ESP32-C3 board) does not apply to this setup.
- TX current at 3.3 V: about 8 mA (optocoupler) + 5 mA (red LED). The ESP pin can handle that.

## Firmware

Two options:

- **ESPHome** (recommended): [esphome/ebus-adapter.yaml](../../esphome/ebus-adapter.yaml) is a
  UART↔TCP bridge on port 9999 for ebusd (`-d <ip>:9999 --latency=100…200`). Reading is reliable;
  writing through the plain bridge is less robust (no enhanced protocol).
  [esphome/ebus-native.yaml](../../esphome/ebus-native.yaml) uses
  the [r00tat fork](https://github.com/r00tat/esphome-ebus) of
  [CommunityFirmware/esphome-ebus](https://github.com/CommunityFirmware/esphome-ebus): the ESP is an
  eBUS initiator itself, without ebusd. UART not inverted for the xyzroe adapter; start with
  `listen_only: true`.
- **ebusd-esp** (archived since 06/2024, still runs on classic ESP32):

  ```bash
  # esptool: pip install esptool
  esptool.py --chip esp32 --port /dev/cu.usbserial-XXXX erase_flash
  esptool.py --chip esp32 --port /dev/cu.usbserial-XXXX write_flash 0x0 ebus-v3_lolin32_factory.bin
  ```

  Image: <https://github.com/john30/ebusd-esp/tree/master/dist>. Then connect to the ESP's access
  point (configuration page `http://192.168.4.1`), enter your Wi-Fi and check that the mode
  "enhanced on port 9999" is set.

## Bring-up

1. Disconnect the heat pump/controller from mains; only then open the terminals.
2. Connect the adapter to the eBUS terminals (e.g. at the VR 920 or at the wall mount of the
   controller). Polarity does not matter (rectifier).
3. **Important:** when the TX LED of optocoupler U1 is off, Q1 pulls the bus via VD2 permanently to
   ~8 V (logical 0) and blocks it. This happens when the ESP is unpowered, booting, or **TX is not
   connected**. So connect all four wires (G, R, T, V) and power the ESP via USB **before** the adapter
   goes onto the eBUS. In read-only mode (`listen_only: true` or ebusd without sending) TX stays high
   (UART idle level) and the bus stays free.
4. ESP with firmware onto the adapter first, then onto the bus. Measure: ~15–24 V on the bus (if it
   drops permanently to ~8 V, disconnect immediately and check TX), ~6–7 V at Y1 pin 8 against GND\*.
5. Start ebusd: `-d <ip>:9999 --latency=100`. In `ebusctl raw` you must see regular `aa` bytes on a
   quiet bus. Only enable sending once reading is stable.
6. Never leave the adapter on the bus without a running ESP. When flashing or rebooting, take the
   adapter off the bus or keep the reboot short (the bus is blocked during boot).

### Keep the bus free during reset

Solder **1 kΩ between X2 pin 3 (TX) and pin 4 (+V, 3V3)**. It keeps the LED of U1 on (calculated
approx. 1.7 mA) while the TX pin of the ESP floats, i.e. during reset and the restart after an OTA update.
10 kΩ is not enough (approx. 0.2 mA). The resistor does **not** help when the ESP has no power: the bus is
then still blocked. The bus voltage during reset has not been measured; to check it, hold RESET and make
sure the bus stays at its idle level.

## Field test

JLCPCB-assembled board with the 1 kΩ resistor and an ESP32-C6 dev board (RX = GPIO3, TX = GPIO2), on a
Vaillant system with VRC 720, heat pump (HMU at 0x08) and VR 920 gateway, December 2026:

| Check | Result |
| --- | --- |
| Active polling, address 0x31, 14 h | 35,528 requests ok, 230 failed (0.6 %) |
| Receive errors | 0 CRC errors |
| Bus arbitration | lost 437 times |
| Values compared with the myVaillant cloud, 7 days | temperatures, water pressure and energy totals agree |
| Energy totals | usable from the heat pump (0x08) with `source_byte` 0x83 / 0x42; the `sum` totals at the controller (0x15) and `power: true` are not usable on this system |

Not measured: TX bit width, bus levels, bus voltage during reset.
