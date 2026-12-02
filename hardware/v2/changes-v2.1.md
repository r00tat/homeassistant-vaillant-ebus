# eBUS-C6: changes v2.0 → v2.1

**As of:** 2 Dec 2026 · Basis: revision list A1–E19 · Calculations:
[scripts/calc_ebus.py](scripts/calc_ebus.py) (`python3 scripts/calc_ebus.py` prints all numbers below)

Summary: the eBUS stage has been redimensioned (R2, RX threshold, TX level, transistors, fail-safe).
The module is now the smaller ESP32-C6-MINI-1-N4, which makes the board 7 mm shorter (32 × 73 mm). J2
is no longer assembled. The BOM has one line per LCSC number. There are nine test pads.
DRC: 0 errors, 0 unconnected items. ERC: 0 violations. All tests pass.

> v2.1 has been superseded by v2.2 (back to the WROOM-1 module, see [changes-v2.2.md](changes-v2.2.md)).
> The eBUS stage values from this document still apply.

## Overview of changes

| No. | Part | v2.0 | v2.1 | Reason |
| --- | --- | --- | --- | --- |
| A1 | R2 (VBUS_E → base Q2) | 1 kΩ 0603 | **4.7 kΩ 0805** (C17673) | 256 mW at 24 V on the bus exceeded the rating; now 54.5 mW worst case (44 % of 125 mW) |
| A2 | C9 (new) | – | **100 nF** VCC_E–GNDB right at Y1 pin 8 (C14663) | Decoupling of the LM393 |
| A3 | R6 / R9 (RX threshold) | 360 kΩ / 1.5 MΩ | **220 kΩ / 2 MΩ** (C22961 / C22976, Basic), R7 stays 100 kΩ | Threshold 12.5 V instead of 17.4 V, hysteresis 0.6 V |
| A4 | VD2 (TX level) | BZT52C7V5S 7.5 V | **1SMA4738A 8.2 V 1 W, SMA** (C2992823) | TX low level 10 V typical instead of 8.6 V; 0.9 W at 100 mA |
| A5 | Q1, Q2 | S8050 (Vceo 25 V) | **MMBT2222A** (C8512, Basic, 40 V / 600 mA) | Voltage margin on the bus (up to 24 V + spikes) |
| A6 | R23 (TX pull-down) | 100 kΩ | **10 kΩ** | Keeps TX reliably low, even against an internal pull-up |
| A7 | R13, R14 (LED series resistors) | 270 Ω | **1 kΩ** | Lower GPIO current, LEDs still bright enough |
| A7 | RX, LED1 | green KT-0805G | **yellow KT-0805Y** (C2296, Basic) | Green LEDs (Vf up to 3.1 V) do not reach 1 mA from 3.3 V through 1 kΩ |
| B8 | D1 | ABS10 (C42406051, Extended) | **MB10S** (C2488, Basic, 1 kV / 1 A) | Saves the Extended fee; new MBS-4 footprint, "+"/"−" on silkscreen |
| B9 | J2 (I²C) | THT pin header, assembled | **solder holes only, not assembled** (DNP) | Saves approx. €3.70 hand-soldering fee; solder in a pin header yourself if needed |
| B11 | BOM | one line per LCSC + value | **one line per LCSC** | Otherwise JLC removes the check mark ("Multiple lines … matched to the same part") |
| C12 | U3 | ESP32-C6-WROOM-1-N8 | **ESP32-C6-MINI-1-N4** (C5736265) | Smaller, board 80 → 73 mm; new pins (no GPIO10/11) |
| D16 | TP1–TP9 (new) | – | Test pads Ø 1.5 mm | Level measurements during bring-up |

New ESP32-C6 pinout, because the MINI-1 has no GPIO10/11:

| Function | v2.0 | v2.1 | Reset state per datasheet (ESP32-C6 v1.6, QFN32) |
| --- | --- | --- | --- |
| eBUS TX (inverted) | GPIO11 | **GPIO2** | IE, no pull-up/-down |
| eBUS RX | GPIO10 | **GPIO3** | IE, no pull |
| Status LED | GPIO2 | **GPIO14** | no pull, IE after reset |
| I²C SDA / SCL | GPIO6 / GPIO7 | unchanged | GPIO6 WPU after reset, GPIO7 IE |

Avoided: the strapping pins GPIO4/5/8/9/15, USB GPIO12/13, UART0 and GPIO18–23 (internal pull-up during
reset). The ESPHome configuration [../../esphome/ebus-v2.yaml](../../esphome/ebus-v2.yaml) was updated
(GPIO2/3/14, `flash_size: 4MB`) and validated with `esphome config`. (v2.2 changes the LED to GPIO10 and
the flash size to 8MB.)

## A1 – R2 and zener current of VD3

Q2 works as an emitter follower: VCC_E = Vz(VD3) − Vbe. The current through R2 feeds VD3 and the base of Q2.

- Assumptions (worst case): Vf per bridge diode 0.5–0.9 V, Vz(VD3) 7.0–7.9 V, VCC_E load at bus high approx.
  4.5 mA, hFE(Q2) ≥ 75 → Ib ≤ 60 µA.
- Power dissipation at 24 V on the bus: P = (24 − 2·0.5 − 7.0)² / R2.
- Zener current at 15 V on the bus: Iz = (15 − 2·0.9 − 7.9) / R2 − Ib.

| R2 | P at 24 V (worst / typ) | Iz at 15 V (worst / typ) |
| --- | --- | --- |
| 1 kΩ (v2.0) | 256 mW | – |
| 5.1 kΩ | 50.2 mW | 0.98 mA |
| **4.7 kΩ (v2.1)** | **54.5 mW / 48.5 mW** | **1.07 mA / 1.24 mA** |

**Deviation:** no standard value meets both requirements (P < 50 mW and Iz ≥ 1 mA) at the same time in the
worst case. P < 50 mW requires R2 ≥ 5.12 kΩ, Iz ≥ 1 mA requires R2 ≤ 5.02 kΩ. Iz ≥ 1 mA was given
priority, because VD3 stabilizes the comparator supply and therefore the RX threshold. To handle the
dissipation, the package was increased to 0805 (125 mW). 54.5 mW is 44 % of the rating.
Typically P is 48.5 mW.

## A3 – RX threshold (comparator 2)

- IN− = REF = VCC_E · (R5 + R3) / (R8 + R5 + R3) = 0.505 · VCC_E.
- IN+: R6 from VBUS_E, R7 to GNDB, R9 positive feedback from the output.
- Output low (U2 LED on): approx. 0.05–0.4 V.
- Output off: VCC_E minus Vf of the U2 LED at µA level (0.8–1.15 V).
- Bus threshold = threshold at VBUS_E + 2 · Vf(D1).

Worst-case assumptions: VD3 7.0–7.9 V, Vbe 0.6–0.7 V (so VCC_E 6.30–7.30 V, REF 3.15–3.72 V),
bridge voltage 2 × 0.5–0.9 V, resistors ±1 %, LM393 offset ±7 mV.

All combinations of Basic resistors were searched with `--search`. Target: center
12.5–13 V and hysteresis 0.5–1 V. Selected: **R6 = 220 kΩ, R7 = 100 kΩ (unchanged), R9 = 2 MΩ**.

| | rising | falling | center | hysteresis |
| --- | --- | --- | --- | --- |
| v2.1 typical | 12.83 V | 12.21 V | **12.52 V** | **0.62 V** |
| v2.1 worst case | max. 14.06 V | min. 10.87 V | – | 0.52–0.72 V |
| v2.0 typical (360k/100k/1.5M) | 18.09 V | 16.74 V | 17.4 V | 1.36 V |
| v2.0 worst case | max. 19.76 V | min. 14.97 V | – | – |

The worst-case spread (10.9–14.1 V) comes almost entirely from the tolerance of VD3 (±0.45 V on
VCC_E). eBUS levels: 0 = 9–12 V, 1 = 15–24 V. So even in the worst case the threshold lies between the
levels. Only the lower edge of 10.9 V reaches into the 0 band (9–12 V). For more margin, use a 2 % zener
for VD3. JLC has no Basic part for that.

## A4 – TX low level and power

Bus voltage while sending: U = Vz(VD2) + Vce(Q1) + 2 · Vf(D1).

Assumptions:
- 1SMA4738A: Vz 7.79–8.67 V at Izt 31 mA, Zz 4.5 Ω.
- Vce(Q1): 0.1–0.4 V.
- Vf per bridge diode: 0.5–0.9 V.

| Case | Bus while sending |
| --- | --- |
| min. (formula, Vf 0.5 V) | 8.89 V |
| min. realistic (Vf 0.75 V at 100 mA) | 9.70 V |
| typical | 9.99 V |
| max. (formula, Vf 0.9 V) | 10.87 V |
| max. incl. Zz at 100 mA | 11.18 V |
| v2.0: 7.5 V (BZT52C7V5S) | 8.10–10.10 V |
| Alternative 9.1 V (MMSZ5239B) | 9.75–11.76 V |

8.2 V lands typically right at 10 V and meets the 10–11 V target on average. The 9.1 V variant would reach
11.8 V in the worst case, too close to the 12 V limit. The calculated minimum of 8.89 V only applies
with Vf = 0.5 V. That is unrealistic at bus currents around 100 mA; the bridge diodes then drop approx. 0.75 V.

Power at an assumed 100 mA bus short-circuit current:

| Part | Power |
| --- | --- |
| VD2 | 0.90 W |
| Q1 | 40 mW |
| D1 | 180 mW (1 A type) |

Q1 gets at least 2.55 mA base current through R4 (2.2 kΩ) (forced β = 39), so it is saturated.

**Deviation:** the requirement was VD2 as SOD-123 with ≥ 500 mW. At 100 mA, however, VD2 dissipates 0.9 W.
A 1 W diode in an SMA package was therefore chosen (Extended, like the previous VD2).

## A5 – Q1/Q2

At JLC the BC817 is only available as an Extended part. **MMBT2222A (C8512)** is Basic: Vceo 40 V, Ic 600 mA,
300 mW, hFE ≥ 75 at 10 mA. The package is SOT-23 with the same pin order (1 B, 2 E, 3 C) as before.

## A6/A7 – fail-safe TX and LED currents

- **Reset state of the TX pin:** according to the datasheet (ESP32-C6 v1.6, pin state table QFN32), GPIO2
  has **no** internal pull-up during and after reset. R23 = 10 kΩ pulls it to 0 V.
- Conservatively calculated with an internal pull-up of 30–45 kΩ, as on GPIO11 in v2.0: the pin
  then sees at most **0.85 V** (with 100 kΩ as in v2.0 it would be 2.62 V). The optocoupler LED of U1 only
  conducts noticeably from approx. 1 V (with 270 Ω in series), so it stays dark and the bus stays free.
- **Current from the TX GPIO** while sending a 0 (pin high):

  | Path | Current |
  | --- | --- |
  | U1 LED via 270 Ω | ≤ 8.9 mA |
  | TX LED via 1 kΩ | ≤ 1.8 mA |
  | R23 | 0.34 mA |
  | **Total** | **11.0 mA < 12 mA** |

- **LED currents with 1 kΩ** (3V3 = 3.2–3.4 V; Vf from the datasheet at 20 mA, i.e. pessimistic):

  | LED | best case | typical | worst case |
  | --- | --- | --- | --- |
  | TX red | 1.80 mA | 1.30 mA | 0.60 mA |
  | RX yellow | 1.40 mA | 1.00 mA | 0.60 mA |

  At 1 mA, Vf is clearly lower than the datasheet value at 20 mA (red approx. 1.8 V, yellow approx. 1.9 V).
  In practice approx. 1.2–1.5 mA flow. The worst-case row only results when Vf_max(20 mA) is used.
- **U2 at RX = low:**
  - LED current through R10 (2.2 kΩ) ≥ 2.12 mA. That roughly matches the required 2.4 mA.
  - With CTR ≥ 200 %, U2 can sink up to 4.2 mA collector current.
  - Required are 1.74 mA: R11 with 0.34 mA plus RX LED with 1.4 mA.
  - So U2 saturates with a margin factor of 2.4.

## B – cost and JLC

**B8 D1:** MB10S, C2488, Basic. Footprint pinout: 1 +, 2 −, 3/4 AC. It differs from the ABS10; the netlist
was adjusted accordingly. "+" and "−" are printed next to the pads on the silkscreen.

**B9 J2:** kept as THT, not assembled. The footprint (4 solder holes) remains; J2 is missing from BOM and
CPL. The solder holes are arranged vertically at the right edge, pin 1 (3V3) at the top, silkscreen
"3V3 GND SDA SCL" next to them.

**B10 Extended parts** (JLC parts search as of 2 Dec 2026):

| BOM line | Designator | Qty | LCSC | Part | Basic alternative? |
| --- | --- | --- | --- | --- | --- |
| 1 | J1 | 1 | C165948 | USB-C 16P | no USB-C receptacle as Basic |
| 2 | U3 | 1 | C5736265 | ESP32-C6-MINI-1-N4 | no ESP32 module as Basic |
| 3 | U1, U2 | 2 | C42432283 | ICPL-356 optocoupler | no optocoupler as Basic |
| 4 | U4 | 1 | C2687116 | USBLC6-2SC6 ESD | no USB ESD protection as Basic |
| 5 | F1 | 1 | C69688 | PTC 500 mA 1206 | no PTC fuse as Basic |
| 6 | VD1 | 1 | C19077432 | MMSZ5252B 24 V | no 24 V zener as Basic |
| 7 | VD2 | 1 | C2992823 | 1SMA4738A 8.2 V 1 W | no 1 W zener as Basic |
| 8 | VD3 | 1 | C19077444 | BZT52C7V5S 7.5 V | no 7.5 V zener as Basic |

**8 Extended lines with 9 parts.** v2.0 additionally had D1 (ABS10) and J2 (THT, with hand-soldering fee).
Newly Basic: D1, Q1/Q2, RX/LED1, R2, R6 and R9.

**B11 BOM:** [scripts/export.py](scripts/export.py) now groups by LCSC number. If values differ, the
comment reads "A / B" (e.g. SW1/SW2 "RESET / BOOT"). The BOM therefore has 32 lines and 51 parts.
A test checks that every LCSC number occurs only once.

## C – module change

- ESP32-C6-MINI-1-N4: 13.2 × 16.6 mm, 4 MB flash, chip ESP32-C6FH4 (QFN32).
- The module is mounted sideways, the antenna **flush with the left edge**.
- The board shrinks from 32 × 80 to **32 × 73 mm**.
- To the right of the module there is now room for the pull-ups, the status LED, J2 and the ESP-side test pads.

## D – layout checks

| No. | Check | Result |
| --- | --- | --- |
| D13 | Isolation | 3.0 mm keep-out (y 44–47 mm) across the full width on F.Cu and B.Cu: no track, no via, no fill. A script confirms that no track or via touches the gap. The only copper in the gap is the pads of U1/U2; pad distance across the gap 4.02 mm. All four mounting holes are NPTH without copper ring. |
| D14 | Antenna | Keep-out (no tracks, vias, fills) on both layers: x −1…5.5 mm, y 18.1…36.3 mm, i.e. the whole antenna area up to the edge plus 2.5 mm above and below. The module overhangs by 0 mm; its edge sits on the board edge. Espressif's optimum is to let the antenna stick out beyond the board or to leave 15 mm clearance. On a 32 mm wide board that is not possible; the chosen placement is the recommended variant "antenna at the edge, no copper underneath". |
| D15 | Q1 path | Net class "Power" (0.5 mm) for BUS_A, BUS_B, VBUS_E, Q1_COL. After routing every segment of these nets is ≥ 0.5 mm; where Freerouting had routed narrower, a script widens them afterwards. VD2 and Q1 sit directly on top of each other (3.2 mm apart), the Q1 emitter directly on the GNDB plane. |
| D16 | Test points | TP1 VBUS_E, TP2 VCC_E, TP3 REF, TP4 CMP2_INP, TP9 GNDB (bus side); TP5 EBUS_RX, TP6 EBUS_TX, TP7 +3V3, TP8 GND (ESP side). SMD pads Ø 1.5 mm, labeled, not in BOM/CPL. |
| D17 | DRC / JLC rules | DRC 0 errors, 0 unconnected items, schematic parity ok, ERC 0. Rules: via min. 0.3/0.45 mm (used 0.3/0.5 and larger), clearance min. 0.127 mm (default 0.2 mm, USB-C 0.1 mm at the pad per JLC capabilities), text height min. 0.8 mm. The 34 warnings only concern silkscreen overlaps and silkscreen at the board edge (U3, J1). |

## E – output

v2.1 produced Gerber ZIP, JLC BOM (32 lines), JLC CPL (51 parts, all on top) and an updated browser
ordering prompt (pin 1 table, D1 MB10S, J2 DNP, Extended list). These files have been superseded by the
v2.2 output in [manufacturing/](manufacturing/), including the current
[ordering prompt](manufacturing/jlcpcb-prompt.md).

**Rotations (E18):**
- All footprints come from the EasyEDA/LCSC library, which JLC also uses for its preview.
  The CPL rotations are therefore the KiCad rotations without correction.
- The pin 1 positions of all polarized parts were checked by script; they are listed in the table in the prompt:
  - U1 pin 1 top right, U2 pin 1 bottom left.
  - U3 pin 1 bottom left, antenna left.
  - Q1/Q2: collector left.
  - D1: "+" top left.
  - All diode and LED cathodes left, VD1 at the bottom.
- The JLC preview itself could not be checked here. Check D1 (new footprint), U1/U2 and VD2 in the preview
  when ordering; the prompt says so as well.

## Addendum: corrections from the review (2 Dec 2026)

After a review of v2.1 before ordering. The numbers in A1, A3 and A6/A7 above show the state
before the review; the values here and the output of `python3 scripts/calc_ebus.py` are authoritative.

| No. | Part / location | before | now | Reason |
| --- | --- | --- | --- | --- |
| R1 | R10 (LED U2) | 2.2 kΩ | **1.5 kΩ** (C22843, Basic) | U2 LED current ≥ 3.3 mA instead of 2.1 mA. Required CTR 52 % instead of 82 %. With CTR ≥ 200 % (rank C, see below) and a derating for 110 °C and aging (× 0.49) the margin is 1.9× instead of 1.2×. R14 stays 1 kΩ |
| R7 | R1 (load U1) | 20 kΩ | **4.7 kΩ** (C23162, Basic) | U1 was overdriven 18× and then turns off slowly (stretches the transmitted 0). Now 4.3×. According to the [datasheet](https://cdn.semikey.com/upload/pdfs/7f/f6/7ff6d984ccd2cdf5c07472a7455690e6.pdf) figure 10, switching time rises with load resistance (approx. 40 µs at 10 kΩ, measured unsaturated) |
| R2 | Mounting holes | copper from 1.85 mm from the center | **Ø 7 mm copper-free** (keep-out, both layers) | Screw head/washer sat over GND or GNDB, separated only by solder mask |
| R3 | VBUS_USB, +5V, +3V3 | 0.225–0.3 mm | **0.5 mm** (net class "Supply", vias 0.6/0.3) | Current peaks of the ESP32-C6 (approx. 350 mA). VBUS_USB narrows to 0.375 mm only at the pads of the USB-C receptacle |
| R4 | VD3 | BZT52C7V5S (±6 %) | **BZT52B7V5S ±2 %** (C5338313, Extended as before) | RX threshold worst case 11.4–13.65 V instead of 10.9–14.1 V, so no longer in the 0 band below 11 V |
| R5 | VD1 | MMSZ5252B 24 V | **MMSZ5254BT1G 27 V** (C235772, Extended as before) | The 24 V type conducts from 22.8 V, and with 24 V on the bus up to 23 V can appear. Now from 25.65 V. R2 then carries at most 94 mW (0805, 125 mW) |
| R6 | Antenna | keep-out ±2.5 mm | **±5 mm** (y 15.6–38.8 mm), R23 and R12 moved | More copper-free distance at the antenna ends |
| R8 | `calc_ebus.py` | – | Section A1b: supply while sending a 0 | VD3 then gets hardly any current; VCC_E stays at ≥ 6.71 V |

New values: VCC_E 6.65–7.05 V, REF 3.33–3.60 V. R2: 52.1 mW worst case at 24 V, Iz(VD3) ≥ 1.12 mA at 15 V.
Optocoupler: the part in the BOM is the ICPL-356-50CE, according to the
[datasheet](https://cdn.semikey.com/upload/pdfs/7f/f6/7ff6d984ccd2cdf5c07472a7455690e6.pdf) (Isomicron,
V01 of 23 Jul 2023) rank C with CTR 200–400 % at 5 mA / 5 V. The aging derating (× 0.75) is an assumption;
it is not in the datasheet. While sending a 0, VCC_E stays at ≥ 6.71 V.

BOM: 32 lines (R10 has its own line, the 20 kΩ line is gone), 51 parts, still 8 Extended lines. In the
Extended table above, the new LCSC numbers apply to VD1 and VD3. DRC: 0 errors, 0 unconnected items,
32 warnings (silkscreen only). ERC: 0. All 17 tests pass.

Not changed:
- **TX bit width:** R1 has been reduced, but the measurement is still step 6 of the bring-up ([README](README.md)).
- **USB D+/D−:** still routed by the autorouter (37 and 42 mm, 3 and 2 vias). Not critical for Full Speed.
- **AMS1117:** stays; a low-dropout LDO would be another Extended part.

## Open

- Hardware test pending, especially fail-safe TX, RX threshold and TX level (test points TP1–TP9,
  bring-up in the [README](README.md)).
- The RX threshold spreads 11.4–13.65 V in the worst case (with the 2 % zener). If reception is unreliable,
  measure VCC_E at TP2 and adjust R6 if necessary.
