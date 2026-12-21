# eBUS adapter v2: specification

**As of:** 2 Dec 2026. **Historical: describes v2.0** (WROOM-1, GPIO10/11, 30 × 65 mm). No longer
maintained; the current documents are [README.md](README.md) and [changes-v2.3.md](changes-v2.3.md).

> **Revision v2.3 (21 Dec 2026):** RX and TX LEDs can be switched off via GPIO19 and GPIO18. See
> [changes-v2.3.md](changes-v2.3.md).

> **Revision v2.2 (2 Dec 2026):** back to the ESP32-C6-WROOM-1-N8 (JLC Economic PCBA), mounted sideways with
> the antenna at the right long edge, board 32 × 80.8 mm, status LED on GPIO10. See
> [changes-v2.2.md](changes-v2.2.md).

> **Revision v2.1 (2 Dec 2026):** ESP32-C6-MINI-1-N4 module instead of the WROOM-1, pins TX GPIO2 / RX GPIO3 /
> LED GPIO14, new values in the eBUS stage. This specification describes v2.0; for v2.1 the authoritative
> documents are [changes-v2.1.md](changes-v2.1.md) and [README.md](README.md).

> Addendum 2 Dec 2026: USB-C now sits at the top narrow end, the module is mounted sideways (antenna at the
> left long edge), and the eBUS terminal block has been replaced by two solder holes (not assembled). Board
> 32 × 80 mm. [README.md](README.md) is authoritative.

## Goal

A single, fully assembled board: eBUS interface and ESP32-C6 on one PCB, powered via USB-C. No more wiring
between adapter and ESP, and therefore no wrong pinout.

## Decisions (2 Dec 2026)

| Topic | Decision |
| --- | --- |
| Microcontroller | **ESP32-C6-WROOM-1-N8** (PCB antenna, 8 MB flash), USB built into the chip |
| Power | **USB-C 5 V**, same connector for flashing and logs |
| Form factor | approx. **30 × 65 mm**, 2 layers, 1.6 mm, **4 × M3** mounting holes |
| Extras | Boot and reset buttons, status LED, I²C header (3V3, GND, SDA, SCL) |
| eBUS circuit | xyzroe eBus-TTL (v1) with the parts used for the JLC v1 order, **fail-safe TX** (see below) |
| Tooling | KiCad 10 driven by scripts, Freerouting, DRC/ERC, output via `kicad-cli` |
| Manufacturing | JLCPCB PCBA Economic, parts on top, terminal block assembled as THT |

## Circuit

### eBUS section (bus side, ground GND\*)

Taken from v1 (netlist extracted from the iBOM data of the
[xyzroe eBus-TTL adapter](https://github.com/xyzroe/eBus-TTL-adapter), see also
[../v1/](../v1/README.md)): D1 ABS10, VD1 24 V, VD2/VD3 7.5 V, Q1/Q2, Y1 LM393,
U1/U2 optocouplers, R1–R10, C1, C2, X1 terminal block 5.08 mm.

**Change: fail-safe TX.** In v1, when the TX LED of U1 is off, input 1IN− is pulled to 0 V through R1, the
comparator output turns off, R4 switches Q1 on and the bus is held at logic 0 permanently (blocked).
This happens when the ESP is unpowered, while it boots, and when TX is left open. In v2 the inputs of
comparator 1 are swapped:

- 1IN+ (pin 3) ← emitter of U1 and R1 (previously 1IN−)
- 1IN− (pin 2) ← reference divider R3/R5 (previously 1IN+)

Result: LED off → output low → Q1 off → **bus free**. LED on → Q1 pulls the bus to 0. The logic on the
TX pin is therefore inverted: in ESPHome the TX pin gets `inverted: true`, the UART idle level (high)
becomes pin low, LED off, bus free. The red TX LED now lights up only when a 0 is actually being sent.
RX is unchanged (not inverted).

### ESP section (ground GND)

| Block | Parts |
| --- | --- |
| USB-C | 16-pin receptacle, CC1/CC2 each 5.1 kΩ to GND, D+/D− directly to GPIO13/GPIO12 |
| Protection | USBLC6-2SC6 (ESD on D+/D−/VBUS), 500 mA PTC fuse in VBUS |
| 3.3 V | AMS1117-3.3, 10 µF at the input, 22 µF + 100 nF at the output, 10 µF + 100 nF right at the module |
| Reset | EN: 10 kΩ to 3V3, 1 µF to GND, RESET button to GND |
| Boot | GPIO9: 10 kΩ to 3V3, BOOT button to GND; GPIO8: 10 kΩ to 3V3 (required for download mode) |
| Status LED | GPIO2 → 1 kΩ → green LED → GND |
| I²C | 1×4 header: 3V3, GND, SDA = GPIO6, SCL = GPIO7, 4.7 kΩ pull-up each |
| eBUS RX | GPIO10 ← collector of U2 (R11 10 kΩ pull-up to 3V3, R14/RX LED to 3V3) |
| eBUS TX | GPIO11 → R12 → anode of U1 (R13/TX LED in parallel), 100 kΩ pull-down on GPIO11 (defined low while booting = bus free) |

Pin selection per the ESP32-C6-WROOM-1 datasheet v1.4: GPIO8/9 (boot), GPIO4/5/15 (strapping), GPIO12/13
(USB), GPIO16/17 (UART0, boot log) are not used for eBUS.

## Board

- 2 layers, approx. 30 × 65 mm, rounded corners, 4 × M3 (3.2 mm) in the corners.
- **Top:** ESP32-C6 module with the antenna over the top edge. No copper under and next to the antenna on
  either layer (keep-out per datasheet).
- **Middle:** USB-C at the side edge, buttons, regulator.
- **Bottom:** eBUS section with terminal block X1 at the bottom edge.
- **Isolation gap:** at least 3 mm copper-free zone between GND\* and GND across the full width, bridged only
  by U1 and U2. Labels "eBUS" and "USB".
- Ground planes: GND (ESP side) and GND\* (bus side) separated on both layers.
- Silkscreen: I²C header pinout, button names, version "eBUS-C6 v2.0", license notice.

## Deliverables (in `hardware/v2/`)

| File | Content |
| --- | --- |
| `kicad/` | KiCad project (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`), opens in KiCad |
| `scripts/` | Python scripts: circuit/netlist, placement, routing call, export |
| `manufacturing/ebus-c6-v2-gerber.zip` | Gerbers + drill files for JLC |
| `manufacturing/bom-jlc.csv`, `manufacturing/cpl-jlc.csv` | Bill of materials and placement list with LCSC numbers |
| `images/` | Top and bottom side, 3D view, schematic as PDF/PNG |
| `../../esphome/ebus-v2.yaml` | ESPHome for v2 (C6, RX GPIO10, TX GPIO11 inverted, status LED, I²C) |
| `README.md` | Overview, JLC ordering guide, bring-up |

(File names as planned for v2.0; the current names are listed in [README.md](README.md).)

## Checks

- ERC on the schematic and DRC on the board without errors (JLC rules: 0.127 mm track/clearance, 0.3 mm drill).
- Netlist of the eBUS section automatically compared against v1; the only difference: swap at Y1 pin 2/3.
- All parts in stock at JLC/LCSC (at the time of creation), LCSC number in the BOM.
- CPL rotations plausible against the JLC preview; the JLC engineer checks them during the order anyway.
- `esphome config` passes for `ebus-v2.yaml`.

## Out of scope

- Power from the eBUS or via the terminal block, external antenna, enclosure.
- Functional test by JLC; the prototype is tested by the builder after delivery.

## License

The eBUS circuit is by xyzroe (CC BY-NC-SA 4.0). v2 is an adaptation and is therefore also licensed
under CC BY-NC-SA 4.0: non-commercial only, attribution, share alike.
