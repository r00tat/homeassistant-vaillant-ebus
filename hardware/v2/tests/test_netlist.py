import json
import sys
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2))

from scripts.netlist import NETS, V1_RENAMED, ebus_nets_by_refs  # noqa: E402
from scripts.parts import PARTS  # noqa: E402

V1 = V2.parent / "v1" / "reference" / "xyzroe-ibom-pcbdata.json"
V2_REFS = {p.ref for p in PARTS}


def v1_nets_by_refs() -> set[frozenset]:
    """Nets of v1 as sets of refs, restricted to refs that also exist in v2 (X2 header is gone)."""
    data = json.loads(V1.read_text())
    nets: dict[str, set] = {}
    for fp in data["footprints"]:
        for pad in fp["pads"]:
            nets.setdefault(pad["net"], set()).add(V1_RENAMED.get(fp["ref"], fp["ref"]))
    return {frozenset(r & V2_REFS) for r in nets.values() if len(r & V2_REFS) > 1}


def test_ebus_side_matches_v1_except_y1_swap_and_switchable_leds():
    # v2.3: R14 (RX LED) left the 3.3 V net and LED3 (TX LED) left GND, both go to a GPIO instead
    expected = v1_nets_by_refs()
    for v1_net, v23_net in (({"R11", "R14"}, {"R11"}), ({"U1", "U2", "LED3"}, {"U1", "U2"})):
        assert frozenset(v1_net) in expected
        expected.remove(frozenset(v1_net))
        if len(v23_net) > 1:
            expected.add(frozenset(v23_net))
    # Y1 input swap: the ref sets stay the same, only the Y1 pin changes (checked below)
    assert expected == ebus_nets_by_refs()


def test_y1_inputs_swapped_for_failsafe_tx():
    assert ("Y1", "3") in NETS["CMP1_INP"] and ("U1", "3") in NETS["CMP1_INP"] and ("R1", "1") in NETS["CMP1_INP"]
    assert ("Y1", "2") in NETS["CMP1_INN"] and ("R3", "1") in NETS["CMP1_INN"] and ("R5", "1") in NETS["CMP1_INN"]


def test_every_pad_used_once():
    seen = [p for pads in NETS.values() for p in pads]
    assert len(seen) == len(set(seen))


def test_only_known_refs():
    assert {r for pads in NETS.values() for r, _ in pads} <= V2_REFS


def test_ebus_and_esp_grounds_separated():
    gndb = {r for r, _ in NETS["GNDB"]}
    gnd = {r for r, _ in NETS["GND"]}
    # only the optocouplers may touch both sides, and not via ground
    assert not gndb & gnd


def test_esp_pins():
    # ESP32-C6-WROOM-1 pads (datasheet v1.4, table 3-1): 27 = IO2, 26 = IO3, 13/14 = IO12/IO13 (USB D-/D+),
    # 2 = 3V3, 3 = EN, 6/7 = IO6/IO7, 10 = IO8, 15 = IO9, 11 = IO10, 1/28/29-37 = GND
    assert ("U3", "26") in NETS["EBUS_RX"]   # GPIO3
    assert ("U3", "27") in NETS["EBUS_TX"]   # GPIO2
    assert ("R23", "2") in NETS["GND"] and ("R23", "1") in NETS["EBUS_TX"]
    assert ("U3", "13") in NETS["USB_DN"] and ("U3", "14") in NETS["USB_DP"]
    assert ("U3", "2") in NETS["+3V3"] and ("U3", "3") in NETS["EN"]
    assert ("U3", "6") in NETS["SDA"] and ("U3", "7") in NETS["SCL"]
    assert ("U3", "10") in NETS["IO8"] and ("U3", "15") in NETS["BOOT_IO9"]
    assert ("U3", "11") in NETS["LED_STAT"]  # GPIO10 (v2.1: GPIO14, not on the WROOM-1)
    for pad in ["1", "28"] + [str(n) for n in range(29, 38)]:
        assert ("U3", pad) in NETS["GND"], pad


def test_rx_tx_leds_switched_by_gpio():
    # GPIO18 (pad 16) sinks the TX LED, GPIO19 (pad 17) feeds the RX LED; no fixed supply on either LED
    assert set(NETS["TX_LED_K"]) == {("LED3", "1"), ("U3", "16")}
    assert set(NETS["RX_LED_EN"]) == {("R14", "1"), ("U3", "17")}
    assert ("R14", "1") not in NETS["+3V3"] and ("LED3", "1") not in NETS["GND"]


def test_ebus_signals_do_not_depend_on_led_gpios():
    # pull-up, pull-down and optocoupler drive stay on fixed supplies, so LEDs off cannot affect the bus
    assert ("R11", "1") in NETS["+3V3"] and ("R11", "2") in NETS["EBUS_RX"]
    assert ("R23", "1") in NETS["EBUS_TX"] and ("R12", "1") in NETS["EBUS_TX"]
    assert ("U1", "2") in NETS["GND"] and ("U2", "3") in NETS["GND"]


def test_u4_srv05_4_pinout():
    # SRV05-4: 1/3/4/6 are four equal I/O channels, 2 GND, 5 VCC; two channels in parallel per USB line
    assert ("U4", "2") in NETS["GND"] and ("U4", "5") in NETS["+5V"]
    assert {("U4", "3"), ("U4", "4")} <= set(NETS["USB_DP"]) and {("U4", "1"), ("U4", "6")} <= set(NETS["USB_DN"])


def test_wroom_nc_and_strapping_pins_free():
    # 22 = NC, 23 = IO15 (JTAG strapping, floating as in v2.1), 4/5 = MTMS/MTDI strapping
    used = {pad for pads in NETS.values() for ref, pad in pads if ref == "U3"}
    assert not used & {"22", "23", "4", "5"}


def test_leds_one_prefix():
    refs = {r for pads in NETS.values() for r, _ in pads}
    assert {"LED1", "LED2", "LED3"} <= refs and not {"RX", "TX"} & refs


def test_mb10s_bridge_pins():
    # MB10S: 1 +, 2 -, 3/4 AC
    assert ("D1", "1") in NETS["VBUS_E"] and ("D1", "2") in NETS["GNDB"]
    assert {("D1", "4"), ("D1", "3")} == {p for n in ("BUS_A", "BUS_B") for p in NETS[n] if p[0] == "D1"}


def test_v21_additions():
    assert ("C9", "1") in NETS["VCC_E"] and ("C9", "2") in NETS["GNDB"]
    tps = {"TP1": "VBUS_E", "TP2": "VCC_E", "TP3": "REF", "TP4": "CMP2_INP", "TP5": "EBUS_RX",
           "TP6": "EBUS_TX", "TP7": "+3V3", "TP8": "GND", "TP9": "GNDB"}
    for ref, net in tps.items():
        assert (ref, "1") in NETS[net], ref
