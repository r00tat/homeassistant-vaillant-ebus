# eBUS-C6: changes v2.1 → v2.2

**Date:** 2 Dec 2026 · Goal: JLCPCB assembles the whole board as **Economic PCBA**.

## Why

The ESP32-C6-MINI-1-N4 (U3, C5736265) is listed at JLCPCB as "PCBA Type: Standard Only" with
"X-ray Inspection: Required", because of the pads underneath the module. This applies to all MINI
variants, e.g. -H4 (C6553337) as well. Standard PCBA costs USD 25 setup per side, and JLC then also
panelizes the board to 70 × 73 mm with rails.

The ESP32-C6-WROOM-1-N8 (C5366877) is "Economic and Standard" and well stocked (1938 pcs on
2 Dec 2026). It is larger (25.5 × 18 mm instead of 16.6 × 13.2 mm), so the board gets longer.

## Overview

| What | v2.1 | v2.2 |
| --- | --- | --- |
| U3 | ESP32-C6-MINI-1-N4 (C5736265), Standard Only | **ESP32-C6-WROOM-1-N8 (C5366877)**, Economic and Standard, Extended |
| Board | 32 × 73 mm | **32 × 80.8 mm** (+7.8 mm), 2 layers, corner radius 1.5 mm, 4 × M3 in the corners as before |
| U3 orientation | horizontal, antenna at the **left** long edge | horizontal, antenna flush with the **right** long edge (see below) |
| Antenna keepout | antenna + 5 mm above/below | antenna + **15 mm beyond the open antenna end** (Espressif recommendation), see below |
| Flash | 4 MB | 8 MB (ESPHome `flash_size: 8MB`) |
| Status LED | GPIO14 | **GPIO10** (the WROOM-1 has no GPIO14) |
| LED designators | LED1, RX, TX | **LED1, LED2 (RX, yellow), LED3 (TX, red)**; silkscreen "RX"/"TX" next to LED2/LED3 |
| BOM column | LCSC Part # | **JLCPCB Part #** |
| File names | ebus-c6-v2-* | **ebus-c6-v2.2-*** |
| Bottom silkscreen | eBUS-C6 v2.1 | **eBUS-C6 v2.2**, "GPIO10=LED" |
| RESET / BOOT | RESET top right, BOOT top left | RESET top left, BOOT left of the module |
| J2 (I²C, through-holes) | right edge next to the module | **left edge** next to the module, pin 1 at the top (3V3, GND, SDA, SCL) |
| TP5–TP8 | right of the module | below the module (right), labels RX, TX, 3V3, GND as before |
| Thermal vias under the module | – | 12 vias 0.3/0.5 mm in the EPAD (from the Espressif land pattern), **no solder paste**, tented on the bottom |

Unchanged: all other parts and LCSC numbers, the entire eBUS side (only moved down by 7.8 mm), the
isolation gap (3 mm, optocouplers U1/U2 bridging it, no copper in the gap), USB-C at the top, the two
eBUS through-holes at the bottom, test pads TP1–TP9, all strapping circuits.

## Pinout

Source: ESP32-C6-WROOM-1 datasheet v1.4, table 3-1 (matches the EasyEDA symbol of C5366877). Reset
states: ESP32-C6 datasheet v1.6, IO table QFN40.

| Function | GPIO v2.1 | GPIO v2.2 | Module pin v2.2 | Changed? |
| --- | --- | --- | --- | --- |
| eBUS TX (inverted) | GPIO2 | GPIO2 | 27 | no |
| eBUS RX | GPIO3 | GPIO3 | 26 | no |
| **Status LED** | **GPIO14** | **GPIO10** | 11 | **yes** – update firmware |
| I²C SDA / SCL | GPIO6 / GPIO7 | GPIO6 / GPIO7 | 6 / 7 | no |
| BOOT (strapping, 10 kΩ pull-up) | GPIO9 | GPIO9 | 15 | no |
| Strapping (10 kΩ pull-up) | GPIO8 | GPIO8 | 10 | no |
| RESET (10 kΩ / 1 µF) | EN | EN | 3 | no |
| USB D− / D+ | GPIO12 / GPIO13 | GPIO12 / GPIO13 | 13 / 14 | no |
| 3V3 / GND | – | – | 2 / 1, 28, EPAD 29–37 | – |

At reset GPIO10 behaves like GPIO14 did: no pull, then input. GPIO15 (JTAG strapping) and GPIO4/5
(MTMS/MTDI) stay unconnected as in v2.1. Pin 22 is NC. The ESPHome configuration
[../../esphome/ebus-v2.yaml](../../esphome/ebus-v2.yaml) has been updated (`status_led: GPIO10`,
`flash_size: 8MB`).

**Firmware impact:** only the status LED changes (GPIO14 → GPIO10), plus the flash size.

## Module placement and antenna

- The module is placed **horizontally**. Vertical (long side along the board) does not work: the
  antenna would end up at the USB-C or the eBUS edge. Horizontally, 25.5 mm fit into the 32 mm width
  (as in v2.0).
- The antenna is at the **right** edge (module rotated by 270°). This puts USB D−/D+ (pins 13/14) at
  the top left towards USB-C and eBUS RX/TX (pins 26/27) at the bottom right towards the
  optocouplers. With the antenna on the left it would be the other way round, and the traces would
  have to cross under the module.
- Espressif (Hardware Design Guidelines ESP32-C6, "Positioning a Module on a Base Board" and "Keepout
  Zone for ESP32-C6 Module's Antenna"): antenna at the board edge, feed point close to the edge, at
  least 15 mm clearance on the side of the open antenna end, at most 2 mm of board on the feed-point
  side. On the WROOM-1 the feed point is on the pin 28 side (datasheet fig. 10-1), here at the bottom
  right. The open end points up towards USB-C.
- Implementation (keepout on both layers, no traces, vias or copper pours): x 25.5–32 mm,
  y 9.8–43.3 mm. That is the antenna (x 26–32, y 24.8–42.8), 0.5 mm margin to the module and to the
  feed-point side, and 15 mm beyond the open end. At the top it joins the copper-free area around the
  mounting hole. The antenna does not overhang the edge, because JLC only assembles parts that overhang
  the edge with added rails.
- Ground: GND pour on both layers up to the keepout, stitching vias on a 2 mm grid (also under the
  module), and the 12 thermal vias in the EPAD.

## LED BOM fix

In v2.1 JLC did not auto-select the line "LED1,RX" ("There may be multiple types of parts, but one
type of part has been matched. Please check."). Cause: two designator prefixes in one line. The LEDs
are now called LED1, LED2, LED3. The BOM line is "LED1,LED2" (C2296), LED3 has its own line (C84256).
A new test (`test_bom_line_has_one_designator_prefix`) checks that every BOM line has only one prefix.

## JLC "PCBA Type" check (2 Dec 2026)

`python3 scripts/jlc_stock.py pcba` reads the part page `jlcpcb.com/partdetail/...` for every LCSC
number in the BOM and looks for the text "Economic and Standard" or "Standard Only". Cross-check: the
field `componentProductType` embedded in the page (0 = Economic and Standard, 2 = Standard Only;
verified on C5366877, C5736265, C6553337).

Result: **all 32 BOM lines "Economic and Standard"**, none "Standard Only". Stock
(`jlc_stock.py check`): everything in stock, tightest parts U3 (1938), VD3 (2144), VD1 (4542).

Extended parts (8 lines, as in v2.1, only U3 is new): J1 C165948, VD1 C235772, VD2 C2992823,
VD3 C5338313, U1/U2 C42432283, **U3 C5366877**, U4 C2687116, F1 C69688.

## Checks

| Check | Result |
| --- | --- |
| DRC | **0 errors**, 0 unconnected items, schematic parity ok. 22 warnings, silkscreen only (overlapping outlines of neighbouring parts, outline of U3/J1 at the edge) and intentionally modified footprints (U3 thermal vias, J1, J2, X1) |
| ERC | 0 violations |
| Vias | smallest 0.3 mm drill / 0.5 mm diameter; hole-to-hole spacing ≥ 0.5 mm everywhere |
| Traces | smallest 0.18 mm (JLC: 0.127 mm); VBUS/5 V/3V3 and eBUS TX path 0.5 mm |
| Antenna keepout | no copper on either layer (checked via area intersection) |
| Bottom side | no components; no THT assembly (X1, J2 are through-holes only) |
| Tests | 21 passed (`python3 -m pytest tests -q`) |

No paid options are needed. LeadFree HASL instead of OSP costs about EUR 1.10 extra.

## Polarized parts (assembly check, viewed with USB-C at the top)

Computed from the finished board. Only U3 and LED1 are new compared to v2.1.

| Part | What | Pin 1 dot / marking is at |
| --- | --- | --- |
| **U3** | ESP32-C6-WROOM-1 (horizontal) | **antenna points RIGHT**, flush with the right edge; **pin 1 top right** next to the antenna; pins 1–14 at the top, 15–28 at the bottom |
| J1 | USB-C | opening upwards, flush with the top edge (overhangs about 1.2 mm) |
| U4 | USBLC6-2SC6 (SOT-23-6) | pin 1 bottom left |
| U5 | AMS1117-3.3 (SOT-223) | tab on the left, three pins on the right |
| U1 | optocoupler TX (SOP-4) | pin 1 top right |
| U2 | optocoupler RX (SOP-4) | pin 1 bottom left |
| Y1 | LM393 (SOIC-8) | pin 1 bottom left |
| Q1, Q2 | MMBT2222A (SOT-23) | collector on the left, pin 1 bottom right |
| D1 | MB10S | "+" top left, "−" bottom left, AC on the right |
| VD1 | Zener 27 V (SOD-123) | cathode at the bottom |
| VD2 | Zener 8.2 V (SMA) | cathode on the left |
| VD3 | Zener 7.5 V (SOD-323) | cathode on the left |
| **LED1** | LED yellow, status | **vertical, cathode at the bottom** (v2.1: horizontal, cathode on the left) |
| LED2 | LED yellow, "RX" (v2.1: RX) | cathode on the left |
| LED3 | LED red, "TX" (v2.1: TX) | cathode on the left |

## Script changes

- [scripts/parts.py](scripts/parts.py): new U3, LED designators, new placement above the eBUS side,
  `_D = 7.8 mm` offset for everything from the optocoupler rows downwards.
- [scripts/netlist.py](scripts/netlist.py): WROOM-1 pins according to the datasheet, `V1_RENAMED` for
  the comparison with the v1 netlist.
- [scripts/build_pcb.py](scripts/build_pcb.py): thermal vias without paste, ground via at U4 before
  routing, v2.2 texts.
- [scripts/route.py](scripts/route.py): new step `bridge_islands` (connects isolated ground islands with
  the shortest free trace), `drop_close_ground_vias` and hole spacing ≥ 0.5 mm in `place_via`. Found
  along the way: after the SES import, Freerouting vias return `GetDrill() = -1` (net class value); the
  correct call is `GetDrillValue()`.
- [scripts/jlc_stock.py](scripts/jlc_stock.py): new command `pcba`.
- [scripts/export.py](scripts/export.py): v2.2 file names, BOM column "JLCPCB Part #".

## Open

- No 3D model for the WROOM-1: neither EasyEDA nor the KiCad library has one. The renders therefore
  only show the pads of U3. Manufacturing data is not affected.
- `esphome config` was not run for the changed YAML. The change only affects `status_led` and
  `flash_size`.
- Check the radio range inside an enclosure. Espressif recommends 15 mm clearance around the antenna
  inside an enclosure.
- An enclosure designed for v2.1 (73 mm) no longer fits: the board is 7.8 mm longer; the mounting holes
  are still 3 mm (top) and 3.5 mm (bottom) from the edges.
