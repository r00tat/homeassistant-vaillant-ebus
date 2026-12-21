# eBUS-C6: changes v2.2 → v2.3

**Date:** 21 Dec 2026 · Goal: the RX and TX LEDs can be switched off after the initial setup.

## Why

The RX LED flickers with all bus traffic and the TX LED with every transmission. That helps during bring-up
but is distracting in normal operation. Up to v2.2 both LEDs were wired to 3.3 V and GND and could not be
switched off.

## Circuit

| LED | v2.2 | v2.3 | Enabled | Disabled |
| --- | --- | --- | --- | --- |
| LED2 "RX" (yellow) | 3V3 → R14 → LED2 → EBUS_RX | **GPIO19** (module pin 17) → R14 → LED2 → EBUS_RX | GPIO19 high | GPIO19 low |
| LED3 "TX" (red) | EBUS_TX → R13 → LED3 → GND | EBUS_TX → R13 → LED3 → **GPIO18** (module pin 16) | GPIO18 low | GPIO18 high |

No parts were added, moved or replaced. The LEDs still follow the bus signals directly in hardware; the two
GPIOs only enable them.

- **eBUS unaffected:** the pull-up R11, the pull-down R23 and the optocouplers stay on fixed supplies. A test
  checks this (`test_ebus_signals_do_not_depend_on_led_gpios`).
- **LED current:** at most 1.8 mA through 1 kΩ, as before. GPIO19 sources it, GPIO18 sinks it.
- **Disabled LEDs are reverse biased with at most 3.3 V.** LED3 (NCD0805R1) is specified for 5 V maximum reverse
  voltage and at most 10 µA leakage at 5 V. Through the 10 kΩ of R11 or R23, 10 µA shifts the signal by only
  0.1 V. The values of LED2 (KT-0805Y) were not confirmed from its own datasheet; other KENTO 0805 LEDs
  are specified with the same 5 V / 10 µA.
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

## Checks

| Check | Result |
| --- | --- |
| DRC | **0 errors**, 0 unconnected items, schematic parity ok; 22 warnings of the same types as in v2.2 |
| ERC | 0 violations |
| BOM / CPL | same content as v2.2 (32 lines, 51 parts), only the file names changed |
| Stock | all parts in stock on 21 Dec 2026 (`jlc_stock.py check`) |
| Tests | 23 passed |
| ESPHome | `esphome config` valid (ESPHome 2026.12.2); not compiled, not run on hardware |

The board was routed again, so the traces differ from v2.2 in other places as well.
