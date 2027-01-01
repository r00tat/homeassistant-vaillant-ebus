# eBUS-C6 v2.3: eBUS adapter with an ESP32-C6 on one board

**Status:** revision **2.3** is complete (DRC/ERC clean) but has **not been manufactured or tested in
hardware yet**. v2.3 makes the RX and TX LEDs switchable: [changes-v2.3.md](changes-v2.3.md). v2.2 switched the module to the ESP32-C6-WROOM-1-N8 so that JLCPCB can assemble
everything as **Economic PCBA** (the MINI-1 is "Standard only" there): [changes-v2.2.md](changes-v2.2.md).
The changes v2.0 → v2.1 (eBUS stage, review) are in [changes-v2.1.md](changes-v2.1.md).

The [v1 field test](../v1/README.md#field-test) showed no need for further circuit changes. It does not
cover the v2 TX stage (inverted input, R1 = 4.7 kΩ), so the measurements in [Bring-up](#bring-up)
are still required.

One fully assembled board instead of an adapter plus an ESP dev kit: the eBUS interface (circuit from the
xyzroe eBus-TTL adapter, re-dimensioned in v2.1) and an ESP32-C6-WROOM-1 on a single PCB, powered and
flashed over USB-C. No wires between adapter and ESP, no wrong pinout, and the bus stays free as long as
the ESP is not transmitting (fail-safe TX, see below).

Specification: [spec.md](spec.md)

| Top | Bottom | 3D |
| --- | --- | --- |
| ![Top side](images/top.png) | ![Bottom side](images/bottom.png) | ![3D view](images/3d.png) |

Schematic: [images/schematic.pdf](images/schematic.pdf) ([PNG](images/schematic.png)).

## Key data

| Feature | Value |
| --- | --- |
| Size | **32 × 80.8 mm** (v2.1: 32 × 73 mm), 2 layers, 1.6 mm, corner radius 1.5 mm |
| Layout | top (narrow edge) **USB-C**, RESET, regulator · below it the ESP32-C6 rotated 90°, **antenna flush with the right long edge** (no copper on either layer below it and 15 mm beyond the open antenna end, per Espressif), J2 and BOOT to its left · eBUS at the bottom |
| Mounting | 4 × M3 (3.2 mm, NPTH without copper ring) in the corners, Ø 7 mm copper-free around each hole on both layers (screw head/washer) |
| Microcontroller | ESP32-C6-WROOM-1-N8 (18 × 25.5 mm, PCB antenna, 8 MB flash, Wi-Fi 6, BLE, Thread/Zigbee), "Economic and Standard" at JLC |
| Power | USB-C 5 V → PTC 500 mA → AMS1117-3.3; ESD protection SRV05-4; VBUS/5 V/3V3 traces 0.5 mm |
| eBUS | **2 solder holes** on a 5.08 mm pitch (1.6 mm drill) at the bottom edge: solder the wires in directly or fit a 2-pole 5.08 mm screw terminal. Polarity does not matter (bridge rectifier D1), powered from the bus |
| Isolation | optocouplers U1 (TX) and U2 (RX), 3 mm copper-free gap between GND (USB/ESP) and GNDB (bus) on both layers; pad clearance across the gap 4.0 mm |
| Controls | RESET and BOOT buttons, yellow status LED LED1, LEDs LED2 "RX" (yellow) and LED3 "TX" (red), each can be switched off in the firmware / Home Assistant |
| Expansion | J2 1×4 (2.54 mm, **not assembled**): 3V3, GND, SDA, SCL (4.7 kΩ pull-ups) |
| Test points | 9 test pads Ø 1.5 mm (see below) |

## Connections

**X1 – eBUS** (2 solder holes, 5.08 mm, bottom edge; silkscreen "eBUS any polarity", "+" and "−"):

| Pin | Silkscreen | Function | Connect to |
| --- | --- | --- | --- |
| 1 (square pad) | + | eBUS line, via rectifier D1 | BUS **+** on the controller (e.g. VRC 720) or the heat pump |
| 2 (round pad) | − | eBUS line, via rectifier D1 | BUS **−** on the controller or the heat pump |

Both pins go to the AC inputs of D1, so the polarity **does not matter**: swapped, the board works the
same. "+" and "−" only help with tidy wiring. The bus side is powered from the eBUS and galvanically
isolated from USB/ESP by the optocouplers.

**J1 – USB-C** (top edge): 5 V power, flashing and logs (USB Serial/JTAG of the ESP32-C6).

**J2 – I²C** (4 solder holes, 2.54 mm, vertical at the left edge next to the module, pin 1 at the top;
silkscreen to the right). JLC does not assemble J2; solder in a pin header yourself if you need it:

| Pin | Silkscreen | Function |
| --- | --- | --- |
| 1 (square pad) | 3V3 | 3.3 V from the regulator, max. approx. 200 mA for sensors |
| 2 | GND | ground (ESP side) |
| 3 | SDA | GPIO6, 4.7 kΩ pull-up |
| 4 | SCL | GPIO7, 4.7 kΩ pull-up |

**Test pads** (Ø 1.5 mm, label next to them; the ground of the bus side is GNDB, not GND):

| Pad | Silkscreen | Net | Expected |
| --- | --- | --- | --- |
| TP1 | VB | VBUS_E (bus after rectifier) | bus idle level minus approx. 1.4 V (approx. 14–23 V), approx. 8.5–9.5 V while sending a 0 |
| TP2 | VCC | VCC_E (comparator supply) | 6.65–7.05 V |
| TP3 | REF | comparator reference | 0.505 × VCC_E, approx. 3.5 V |
| TP4 | IN+ | comparator 2 IN+ (RX threshold) | swings around REF |
| TP9 | GB | GNDB | reference for TP1–TP4 |
| TP5 | RX | EBUS_RX (GPIO3) | 3.3 V idle |
| TP6 | TX | EBUS_TX (GPIO2) | 0 V idle (inverted) |
| TP7 | 3V3 | +3V3 | 3.2–3.4 V |
| TP8 | GND | GND | reference for TP5–TP7 |

## ESP32-C6 pin assignment

ESP32-C6-WROOM-1 (datasheet v1.4, table 3-1). Compared to v2.1 only the status LED changed
(GPIO14 → GPIO10, the WROOM-1 has no GPIO14). v2.3 adds GPIO18/19 for the RX/TX LEDs:

| GPIO | Function | Note |
| --- | --- | --- |
| GPIO3 | eBUS RX | not inverted, 10 kΩ pull-up |
| GPIO2 | eBUS TX | **inverted** (`inverted: true`), 10 kΩ pull-down; no internal pull during reset (ESP32-C6 datasheet v1.6, IO reset state table) |
| GPIO10 | status LED | active high (v2.1: GPIO14) |
| GPIO18 | TX LED enable | **active low** (`inverted: true`), sinks the current of LED3; high = LED always off |
| GPIO19 | RX LED enable | active high, feeds LED2 via R14; low = LED always off |
| GPIO6 / GPIO7 | I²C SDA / SCL | header J2 |
| GPIO9 | BOOT button | 10 kΩ pull-up, pressed during reset = download mode |
| GPIO8 | strapping | 10 kΩ pull-up |
| EN | RESET button | 10 kΩ / 1 µF |
| GPIO12 / GPIO13 | USB D− / D+ | USB Serial/JTAG of the chip |

Free and not broken out: GPIO0, 1, 4, 5, 11, 15, 20–23, U0RXD/U0TXD. The strapping pins GPIO4/5/8/9/15
and GPIO18–23 (internal pull-up during reset) were avoided for the eBUS. For the LED enables the pull-up
is harmless: it keeps the TX LED off and lets at most a few 10 µA through the RX LED.

## Fail-safe TX (difference to v1)

In v1 the board pulls the bus to logical 0 permanently whenever the TX LED of the optocoupler is off.
That happens when the ESP has no power, while it boots, or when TX is left open. In v2 the inputs of
comparator 1 (Y1 pins 2/3) are swapped:

- LED off → comparator low → Q1 off → **bus free**.
- LED on → Q1 pulls the bus to 0.

The TX pin is therefore inverted. With `inverted: true` the UART idle level (high) becomes pin low, the
LED stays off and the bus stays free. Without power or while booting, R23 (10 kΩ) holds the pin low, even
against an internal pull-up (max. 0.85 V at the pin, see the change report). The red TX LED only lights
up when a 0 is actually being sent, and only while it is enabled (GPIO18 low).

> This change is derived from the v1 netlist and checked in the schematic, but it has **not been
> measured on real hardware yet**. Do not skip step 3 of the bring-up below.

## Files

| File | Content |
| --- | --- |
| [manufacturing/ebus-c6-v2.3-gerber.zip](manufacturing/ebus-c6-v2.3-gerber.zip) | Gerbers (copper, solder mask, paste, silkscreen, outline) + Excellon drill files PTH/NPTH |
| [manufacturing/ebus-c6-v2.3-bom-jlc.csv](manufacturing/ebus-c6-v2.3-bom-jlc.csv) | JLC BOM: Comment, Designator, Footprint, JLCPCB Part # (32 lines, exactly one per LCSC number, one designator prefix per line; 51 SMD parts; X1, J2 and test pads not included) |
| [manufacturing/ebus-c6-v2.3-cpl-jlc.csv](manufacturing/ebus-c6-v2.3-cpl-jlc.csv) | JLC CPL: Designator, Mid X, Mid Y, Layer, Rotation (all parts on top) |
| [manufacturing/ebus-c6-v2.3-bom.csv](manufacturing/ebus-c6-v2.3-bom.csv) | generic BOM with package and mounting type |
| [manufacturing/jlcpcb-prompt.md](manufacturing/jlcpcb-prompt.md) | prompt for Claude in the browser: fills in the complete JLCPCB order (up to the cart) |
| [manufacturing/drc.json](manufacturing/drc.json), [erc.json](manufacturing/erc.json) | check reports: DRC 0 errors, 0 unconnected items, schematic parity ok; ERC 0 violations |
| [changes-v2.3.md](changes-v2.3.md) | change report v2.2 → v2.3 (RX/TX LEDs can be switched off) |
| [changes-v2.2.md](changes-v2.2.md) | change report v2.1 → v2.2 (module swap, antenna, GPIO, PCBA check, polarised parts) |
| [changes-v2.1.md](changes-v2.1.md) | change report v2.0 → v2.1 with calculations and extended parts list |
| [scripts/calc_ebus.py](scripts/calc_ebus.py) | worst-case calculation of the eBUS stage (`python3 scripts/calc_ebus.py`) |
| [kicad/](kicad/) | KiCad 10 project (board, schematic, library from EasyEDA/LCSC) |
| [../v1/reference/xyzroe-ibom-pcbdata.json](../v1/reference/xyzroe-ibom-pcbdata.json) | netlist data of the original xyzroe board (from its interactive BOM), used by the tests to check the eBUS side against v1 |
| [../../esphome/ebus-v2.yaml](../../esphome/ebus-v2.yaml) | ESPHome configuration for this board |

The DRC warnings only concern the silkscreen (overlapping outlines of neighbouring parts, outlines of U3
and J1 at the board edge) and the intentionally modified footprints (U3 thermal vias without paste, J1,
J2, X1). Pads are cut out of the silkscreen during Gerber export.

All LCSC numbers were in stock on 21 Dec 2026 (`scripts/jlc_stock.py check`), and all 32 BOM lines were
"PCBA Type: Economic and Standard" on 2 Dec 2026 (JLC part pages, `scripts/jlc_stock.py pcba`). 8 BOM
lines are extended parts, 4 of them "Preferred" without a loading fee (list in the v2.3 change report). There is no 3D model for the WROOM-1, so the
renders only show its pads. Stock changes quickly: run the stock check again before you order.

## Ordering at JLCPCB

| Option | Choice |
| --- | --- |
| Layers / thickness | 2 / 1.6 mm, FR-4 |
| Quantity | 5 |
| Colour / silkscreen | green / white |
| Surface finish | LeadFree HASL (JLC defaults to OSP; select HASL actively, approx. €1.10 extra) |
| Copper | 1 oz, vias tented |
| PCBA | **Economic**, top side, PCBA qty 2–5, tooling holes "Added by JLCPCB", Confirm Parts Placement: Yes (watch for the dialog about automatic approval after 72 h) |
| THT | none: X1 and J2 are only solder holes and not in the BOM, so there is no hand-soldering fee |

For the eBUS, solder the two wires directly into X1 or fit a 2-pole screw terminal on a 5.08 mm pitch
(e.g. KF301-2P / DG301-5.0-02P).

### Prompt for Claude in the browser

Ready-to-copy prompt: **[manufacturing/jlcpcb-prompt.md](manufacturing/jlcpcb-prompt.md)**.
With it, Claude in the browser fills in the complete JLCPCB form: Gerber, PCB options, PCBA, BOM/CPL with
part check, placement preview with a pin-1/cathode table for all polarised parts, and shipping. You
upload the three files yourself when Claude asks for them. Claude only puts the order into the cart;
ordering and paying is up to you.

## Bring-up

1. **Visual inspection:** solder bridges at J1 (USB-C, 0.5 mm pitch) and at the module, LED polarity.
2. **USB-C only, no eBUS:** the 3.3 V rail (TP7 against TP8) must read 3.2–3.4 V. First flash over USB
   with [../../esphome/ebus-v2.yaml](../../esphome/ebus-v2.yaml). If the chip is not detected, hold BOOT,
   press RESET briefly, release BOOT. After that, update over the air (Wi-Fi).
3. **Check fail-safe, still without eBUS:** ESP running, firmware with `listen_only: true`. **Measure
   TP6 against TP8: it must be 0 V**, also while RESET is held. With the switch "TX LED" on, the red LED
   must be off as well. If TP6 is high or the LED is lit permanently, **do not** connect the board to the
   bus. The LED alone is not proof: during reset, or when it is switched off, it stays dark in any case.
4. **Connect the eBUS** (polarity does not matter), ESP powered over USB, still `listen_only: true`.
   Measure against TP9 (GNDB): VCC_E (TP2) 6.65–7.05 V, REF (TP3) approx. 3.5 V. The yellow RX LED
   flickers with the bus traffic (switch "RX LED" on) and the log shows the bus participants. The communication between
   controller and heat pump must continue undisturbed (check the controller display).
5. Pick a free initiator address (default 0x31), then set `listen_only: false`. If a v1 adapter with the
   same address is still on the bus, take it off first: two devices must not transmit with one address.
6. **Measure the TX bit width** (oscilloscope on TP1 against TP9 while the board transmits): a 0 bit must
   be 416 µs wide. The optocoupler U1 turns off with a delay and lengthens the 0; that is why R1 is
   already 4.7 kΩ instead of 20 kΩ. If it is off by more than approx. 40 µs, reduce R1 further (2.2 kΩ).
   The low level on the bus should be around 9–10 V.
7. **Switch the LEDs off** if the blinking is annoying: "RX LED" and "TX LED" are two separate switches of
   the device in Home Assistant. The state survives a restart.

## Regenerating the design

All data is generated from [scripts/parts.py](scripts/parts.py) (parts, LCSC numbers, placement) and
[scripts/netlist.py](scripts/netlist.py) (nets). Tools: KiCad 10 (`kicad-cli` and the bundled Python
with `pcbnew`), Freerouting 2.5 (Java), easyeda2kicad (only to fetch footprints). The paths in the
scripts assume a macOS KiCad install; adjust `KPY` and the KiCad paths for other systems.

```bash
cd hardware/v2
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 scripts/jlc_stock.py check                     # LCSC stock
python3 scripts/jlc_stock.py pcba                      # PCBA type per part (must be Economic and Standard)
python3 scripts/fetch_footprints.py <easyeda2kicad>    # only for new LCSC numbers
$KPY scripts/build_pcb.py                              # board, zones, DSN
$KPY scripts/route.py <freerouting-2.5.0.jar> 40       # autorouting + ground stitching
python3 scripts/make_schematic.py                      # schematic
python3 scripts/export.py                              # checks, Gerber, BOM/CPL, images
python3 scripts/calc_ebus.py                           # worst-case calculation of the eBUS stage
python3 -m pytest tests -q
```

Freerouting is not deterministic. After a new routing run, traces and stitching vias change;
`export.py` aborts if DRC, ERC or parity report errors.

## License

The eBUS circuit is taken from the [xyzroe eBus-TTL adapter](https://github.com/xyzroe/eBus-TTL-adapter)
(© xyzroe, **CC BY-NC-SA 4.0**). This board is an adaptation and is licensed under the same terms:
non-commercial only, with attribution, share-alike. The notice is also printed on the bottom of the
board. See [../LICENSE](../../LICENSE).
