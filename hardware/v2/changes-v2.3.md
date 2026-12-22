# eBUS-C6: changes v2.2 → v2.3

**Date:** 21 Dec 2026 · Goal: the RX and TX LEDs can be switched off after the initial setup.
On 22 Dec 2026 three parts were replaced to save JLCPCB loading fees ([below](#fee-free-parts)).

## Why

The RX LED flickers with all bus traffic and the TX LED with every transmission. That helps during bring-up
but is distracting in normal operation. Up to v2.2 both LEDs were wired to 3.3 V and GND and could not be
switched off.

## Circuit

| LED | v2.2 | v2.3 | Enabled | Disabled |
| --- | --- | --- | --- | --- |
| LED2 "RX" (yellow) | 3V3 → R14 → LED2 → EBUS_RX | **GPIO19** (module pin 17) → R14 → LED2 → EBUS_RX | GPIO19 high | GPIO19 low |
| LED3 "TX" (red) | EBUS_TX → R13 → LED3 → GND | EBUS_TX → R13 → LED3 → **GPIO18** (module pin 16) | GPIO18 low | GPIO18 high |

The LED change adds, moves or replaces no parts. The LEDs still follow the bus signals directly in hardware; the two
GPIOs only enable them.

- **eBUS unaffected:** the pull-up R11, the pull-down R23 and the optocouplers stay on fixed supplies. A test
  checks this (`test_ebus_signals_do_not_depend_on_led_gpios`).
- **LED current:** at most 1.8 mA through 1 kΩ, as before. GPIO19 sources it, GPIO18 sinks it.
- **Disabled LEDs are reverse biased with at most 3.3 V.** LED3 (NCD0805R1) is specified for 5 V maximum reverse
  voltage and at most 10 µA leakage at 5 V. Through the 10 kΩ of R11 or R23, 10 µA shifts the signal by only
  0.1 V. LED2 (KT-0805Y) is also specified for 5 V, with at most 5 µA.
- **During reset** GPIO18/19 have an internal pull-up: the TX LED is off, the RX LED gets at most a few 10 µA.

> The TX LED is therefore no longer proof of a free bus during reset. Measure TP6 in step 3 of the bring-up
> ([README.md](README.md#bring-up)).

## Firmware

[../../esphome/ebus-v2.yaml](../../esphome/ebus-v2.yaml) has two new switches, "RX LED" and "TX LED". Both are on
after the first flash and keep their state across restarts (`RESTORE_DEFAULT_ON`). Without these switches in the
firmware, both LEDs stay dark (apart from a possible faint RX glow). All other pins are unchanged.

## Boards up to v2.2

These boards cannot switch the LEDs in software. To disable them permanently, desolder R14 (RX LED) and/or R13
(TX LED). R11 and R12 must stay in place, they belong to the eBUS signal path.

## Fee-free parts

JLCPCB charges a loading fee per extended part type. "Preferred" extended parts are exempt on Economic PCBA. The
JLCPCB parts API flags all three new parts as preferred (`preferredComponentFlag`); the quote has to confirm
that no fee is charged. Footprints and Gerbers are unchanged. The BOM changes, and
the CPL rotates VD1 by 180° (see below).

| Ref | Before | Now | Effect |
| --- | --- | --- | --- |
| VD1 | MMSZ5254BT1G (C235772) | **MMSZ5254B (C22395561)** | same values: 25.65–28.35 V, 500 mW, 600 Ω, 0.1 µA at 21 V. No surge rating in the new datasheet |
| VD2 | 1SMA4738A 8.2 V 1 W (C2992823) | **1SMA4737A 7.5 V 1 W (C19077478)** | lower TX low level, see below |
| U4 | USBLC6-2SC6 (C2687116) | **SRV05-4 (C7420376)** | same pinout for our nets (1/3/4/6 I/O, 2 GND, 5 VCC). Two channels in parallel per USB line, approx. 2 pF, fine for USB full speed. Surge 4 A instead of 6 A, ESD ±30 kV as before |

**VD1 rotation:** in the JLCPCB library pin 1 of C22395561 is the anode, on the previous part (and in our
footprint) it is the cathode. With the old CPL, JLCPCB placed VD1 reversed (found in the placement preview). The
CPL now has 270° instead of 90° (`jlc_rot` in `parts.py`). VD2 and U4 have the same pin order as before.

**VD2:** the eBUS specification (V1.3.1) requires 8–10 V, typically 9 V, from a transmitter sending a 0.

| Bus while sending at 100 mA | min. | typical | max. |
| --- | --- | --- | --- |
| 1SMA4738A 8.2 V | 9.7 V | 10.2 V | 11.2 V |
| 1SMA4737A 7.5 V | 9.0 V | 9.5 V | 10.3 V |

- The comparator supply VCC_E drops to 6.0 V instead of 6.7 V in the worst case while sending. The thresholds are
  ratiometric to VCC_E, and the U2 LED still gets 2.9 mA.
- Thermal resistance is 250 °C/W instead of approx. 150 °C/W. That is no problem for short telegrams, but the diode
  would overheat if TX were stuck low (0.8 W continuously at 100 mA).

**Not replaced:** VD3 stays at 2 %. The fee-free BZT52C7V5S (7.0–7.9 V) would widen the RX threshold from
11.4–13.65 V to 10.9–14.1 V, although a receiver has to accept a 0 up to 12 V. For a later board revision,
MM1Z7V5B (C22395537, 2 %, preferred) fits a SOD-123 footprint. No fee-free replacement was found for F1, J1 and U3.

Extended parts with a fee: J1, VD3, U3, F1 (before: also VD1, VD2, U4). U1/U2 were already preferred.

## Checks

| Check | Result |
| --- | --- |
| DRC | **0 errors**, 0 unconnected items, schematic parity ok; 22 warnings of the same types as in v2.2 |
| ERC | 0 violations |
| BOM / CPL | 32 lines, 51 parts; CPL differs from v2.2 only in the VD1 rotation, BOM only in VD1, VD2 and U4 |
| Stock | all parts in stock on 22 Dec 2026 (`jlc_stock.py check`) |
| Tests | 25 passed |
| ESPHome | `esphome config` valid (ESPHome 2026.12.2); not compiled, not run on hardware |

The board was routed again, so the traces differ from v2.2 in other places as well.
