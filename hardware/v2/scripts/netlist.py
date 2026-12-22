"""Connectivity of the eBUS-C6 v2.3 board: net name -> list of (ref, pad number).

Pad numbers refer to the EasyEDA footprints in kicad/lib/ebus_c6_v2.pretty. Pin meaning per footprint:
  D1 MB10S:        1 +, 2 -, 3 AC, 4 AC   (v2.0 ABS10 had 1 AC, 2 AC, 3 +, 4 -)
  Q1/Q2 MMBT2222A: 1 B, 2 E, 3 C
  Y1 LM393:        1 OUT1, 2 IN1-, 3 IN1+, 4 GND, 5 IN2+, 6 IN2-, 7 OUT2, 8 VCC
  U1/U2 ICPL-356:  1 anode, 2 cathode, 3 emitter, 4 collector
  VD1-VD3:         1 K, 2 A
  LED1, LED2 KT-0805Y: 1 A, 2 K    LED3 NCD0805R1: 1 K, 2 A   (different pin order!)
  (LED2 = RX LED, LED3 = TX LED; v2.1 refs RX/TX)
  U3 ESP32-C6-WROOM-1 (datasheet v1.4, table 3-1): 1/28 GND, 29-37 EPAD GND (3x3 sub-pads), 2 3V3,
                      3 EN, 6 IO6, 7 IO7, 10 IO8, 11 IO10, 13 IO12/USB_D-, 14 IO13/USB_D+, 15 IO9,
                      16 IO18, 17 IO19, 26 IO3, 27 IO2
                      (22 NC; IO0/1/4/5/11/15/20-23, RXD0, TXD0 not used)
  TP1-TP9:         test pads (1 pad), not assembled
  J1 USB-C:        A4B9/B4A9 VBUS, A1B12/B1A12 GND, A5 CC1, B5 CC2, A6/B6 D+, A7/B7 D-, 1-4 shell
  U4 SRV05-4:      1/3/4/6 I/O1-4 (1+6 and 3+4 in parallel), 2 GND, 5 VCC
  U5 AMS1117-3.3:  1 GND, 2/4 VOUT, 3 VIN
  SW1/SW2 TS-1187A: pads 1 and 4 used (diagonal, works for either internal pairing)

The eBUS side is v1 (xyzroe eBus-TTL) with one change: the inputs of comparator 1 are swapped
(fail-safe TX, see spec.md). v1 1IN- (R1, U1 emitter) -> v2 1IN+ (Y1.3); v1 1IN+ (R3/R5) -> v2 1IN- (Y1.2).
v2.1 adds C9 (VCC_E decoupling at Y1 pin 8) and test pads; values changed in parts.py (aenderungen-v2.1.md).

ESP32-C6 pins (v2.3, WROOM-1 has no GPIO14): GPIO2 = TX (inverted, no pull at reset, R23 holds it low),
GPIO3 = RX, GPIO10 = status LED (v2.1: GPIO14), GPIO6/7 = I2C, GPIO8/9 = strapping (pull-ups),
GPIO12/13 = USB.
v2.3: the RX/TX LEDs can be switched off. GPIO19 feeds the RX LED (high = enabled), GPIO18 sinks the TX
LED (low = enabled). The eBUS signals themselves do not depend on these two pins.
"""

ESP_GND_PADS = ["1", "28"] + [str(n) for n in range(29, 38)]

NETS: dict[str, list[tuple[str, str]]] = {
    # --- eBUS side -------------------------------------------------------------------------------
    "BUS_A": [("X1", "1"), ("D1", "4")],
    "BUS_B": [("X1", "2"), ("D1", "3")],
    "VBUS_E": [("D1", "1"), ("Q2", "3"), ("R2", "1"), ("R6", "1"), ("VD1", "1"), ("VD2", "1"), ("TP1", "1")],
    "GNDB": [("D1", "2"), ("C1", "2"), ("C2", "2"), ("C9", "2"), ("TP9", "1"), ("Q1", "2"), ("R1", "2"), ("R3", "2"), ("R7", "2"),
             ("VD1", "2"), ("VD3", "2"), ("Y1", "4")],
    "Q2_BASE": [("Q2", "1"), ("R2", "2"), ("C1", "1"), ("VD3", "1")],
    "VCC_E": [("Y1", "8"), ("C9", "1"), ("TP2", "1"), ("Q2", "2"), ("R4", "1"), ("R8", "1"), ("R10", "1"), ("U1", "4")],
    "Q1_COL": [("VD2", "2"), ("Q1", "3")],
    "CMP1_OUT": [("Y1", "1"), ("Q1", "1"), ("R4", "2")],
    "CMP1_INP": [("Y1", "3"), ("R1", "1"), ("U1", "3")],     # swapped (v1: Y1.2)
    "CMP1_INN": [("Y1", "2"), ("R3", "1"), ("R5", "1")],     # swapped (v1: Y1.3)
    "REF": [("Y1", "6"), ("R5", "2"), ("R8", "2"), ("C2", "1"), ("TP3", "1")],
    "CMP2_INP": [("Y1", "5"), ("R6", "2"), ("R7", "1"), ("R9", "1"), ("TP4", "1")],
    "CMP2_OUT": [("Y1", "7"), ("R9", "2"), ("U2", "2")],
    "U2_AN": [("U2", "1"), ("R10", "2")],
    # --- ESP side of the optocouplers --------------------------------------------------------------
    "EBUS_RX": [("U2", "4"), ("R11", "2"), ("LED2", "2"), ("U3", "26"), ("TP5", "1")],
    "RX_LED": [("R14", "2"), ("LED2", "1")],
    "EBUS_TX": [("R12", "1"), ("R13", "1"), ("R23", "1"), ("U3", "27"), ("TP6", "1")],
    "U1_AN": [("R12", "2"), ("U1", "1")],
    "TX_LED": [("R13", "2"), ("LED3", "2")],
    "RX_LED_EN": [("R14", "1"), ("U3", "17")],    # v2.3: GPIO19, high = LED enabled (v2.2: +3V3)
    "TX_LED_K": [("LED3", "1"), ("U3", "16")],    # v2.3: GPIO18, low = LED enabled (v2.2: GND)
    # --- USB and power ---------------------------------------------------------------------------
    "VBUS_USB": [("J1", "A4B9"), ("J1", "B4A9"), ("F1", "1")],
    "+5V": [("F1", "2"), ("U4", "5"), ("U5", "3"), ("C3", "1")],
    "+3V3": [("U5", "2"), ("U5", "4"), ("C4", "1"), ("C5", "1"), ("C6", "1"), ("C7", "1"), ("U3", "2"), ("TP7", "1"),
             ("R11", "1"), ("R15", "1"), ("R16", "1"), ("R17", "1"), ("R19", "1"),
             ("R20", "1"), ("J2", "1")],
    "GND": [("J1", "A1B12"), ("J1", "B1A12"), ("J1", "1"), ("J1", "2"), ("J1", "3"), ("J1", "4"),
            ("U4", "2"), ("U5", "1"), ("C3", "2"), ("C4", "2"), ("C5", "2"), ("C6", "2"), ("C7", "2"),
            ("C8", "2"), ("R21", "2"), ("R22", "2"), ("R23", "2"), ("SW1", "4"), ("SW2", "4"),
            ("LED1", "2"), ("J2", "2"), ("U1", "2"), ("U2", "3"), ("TP8", "1")]
           + [("U3", pad) for pad in ESP_GND_PADS],
    "CC1": [("J1", "A5"), ("R21", "1")],
    "CC2": [("J1", "B5"), ("R22", "1")],
    "USB_DP": [("J1", "A6"), ("J1", "B6"), ("U4", "3"), ("U4", "4"), ("U3", "14")],
    "USB_DN": [("J1", "A7"), ("J1", "B7"), ("U4", "1"), ("U4", "6"), ("U3", "13")],
    # --- ESP32-C6 --------------------------------------------------------------------------------
    "EN": [("U3", "3"), ("R15", "2"), ("C8", "1"), ("SW1", "1")],
    "BOOT_IO9": [("U3", "15"), ("R16", "2"), ("SW2", "1")],
    "IO8": [("U3", "10"), ("R17", "2")],
    "LED_STAT": [("U3", "11"), ("R18", "1")],
    "LED_STAT_A": [("R18", "2"), ("LED1", "1")],
    "SDA": [("U3", "6"), ("R19", "2"), ("J2", "3")],
    "SCL": [("U3", "7"), ("R20", "2"), ("J2", "4")],
}

# refs of the v1 design (xyzroe eBus-TTL) that also exist in v2
V1_REFS = {"X1", "D1", "VD1", "VD2", "VD3", "Q1", "Q2", "Y1", "C1", "C2", "U1", "U2",
           "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14",
           "LED2", "LED3"}  # v1 refs RX/TX, renamed in v2.2 (V1_RENAMED)

# v1 ref -> v2.2 ref (one designator prefix per JLC BOM line)
V1_RENAMED = {"RX": "LED2", "TX": "LED3"}

# nets whose v1 counterpart contained parts that v2 replaced (X2 header, +5V from the ESP)
NET_OF_PAD = {pad: net for net, pads in NETS.items() for pad in pads}


def ebus_nets_by_refs() -> set[frozenset]:
    """Nets as sets of v1 refs (only nets connecting at least two v1 refs), for the v1 comparison."""
    out = set()
    for pads in NETS.values():
        refs = frozenset(r for r, _ in pads if r in V1_REFS)
        if len(refs) > 1:
            out.add(refs)
    return out
