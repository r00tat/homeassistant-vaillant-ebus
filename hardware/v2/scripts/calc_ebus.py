#!/usr/bin/env python3
"""Worst-case calculations for the eBUS front-end of eBUS-C6 v2.1 (system python3, no dependencies).

Prints the numbers used in aenderungen-v2.1.md: R2 (Q2 supply), RX threshold (comparator 2), TX low level,
LED and optocoupler currents. Run: python3 scripts/calc_ebus.py [--search]

Circuit (see scripts/netlist.py):
  VBUS_E = Vbus - 2 Vf(D1). Q2 emitter follower: VCC_E = Vz(VD3) - Vbe(Q2), R2 VBUS_E -> base, VD3 base -> GNDB.
  REF = VCC_E * (R5 + R3) / (R8 + R5 + R3) on comparator 2 IN- (Y1.6).
  Comparator 2 IN+ (Y1.5): R6 from VBUS_E, R7 to GNDB, R9 from the output (positive feedback, hysteresis).
  Output low: U2 LED on via R10 from VCC_E -> RX low. Output off: node at VCC_E - Vled(~uA).
  TX: Q1 pulls VBUS_E through VD2 to GNDB -> Vbus_low = Vz(VD2) + Vce(Q1) + 2 Vf(D1).
"""

import itertools
import sys

# --- part tolerances --------------------------------------------------------------------------------
VF_D1 = (0.5, 0.9)          # per bridge diode, MB10S, small to 100 mA current
VZ_VD3 = (7.35, 7.65)       # BZT52B7V5S, 2 % (v2.1 before the review: BZT52C7V5S, 7.0..7.9 V)
VZ_VD3_OLD = (7.0, 7.9)
VZ_VD1 = (25.65, 28.35)     # MMSZ5254B 27 V clamp (before the review: MMSZ5252B 24 V, 22.8..25.2 V)
R4, R10, R1 = 2.2e3, 1.5e3, 4.7e3
R14 = 1e3                   # RX LED series resistor (load on U2)
# ICPL-356-50CE (Isomicron datasheet V01, 2023/07/23): rank C, CTR 200..400 % at IF 5 mA, VCE 5 V.
# Fig. 7: at VCE 0.4 V and IF 2..5 mA the normalized CTR is ~1.0; fig. 8: x0.65 at 110 degC (VCE 0.4 V).
# Ageing x0.75 is an assumption (not in the datasheet).
CTR_MIN = 2.0
CTR_DERATE = 0.65 * 0.75
VBE_Q2 = (0.6, 0.7)
VOL_CMP = (0.05, 0.4)       # LM393 output low at ~2.5 mA
VLED_UA = (0.8, 1.15)       # U2 IR LED forward voltage at ~1 uA (comparator output off)
OFFSET = 0.007              # LM393 input offset, worst case 7 mV
R_TOL = 0.01

R3, R5, R8 = 51e3, 51e3, 100e3
BASIC = [47e3, 56e3, 68e3, 75e3, 82e3, 100e3, 120e3, 150e3, 200e3, 220e3, 300e3, 330e3, 470e3, 1e6, 2e6]


def fmt_r(r: float) -> str:
    return f"{r / 1e6:g}M" if r >= 1e6 else f"{r / 1e3:g}k"


def vcc_e_range(vz=None):
    vz = vz or VZ_VD3
    return vz[0] - VBE_Q2[1], vz[1] - VBE_Q2[0]


def ref(vcc: float, tol: int = 0) -> float:
    """REF divider; tol = -1/0/+1 skews the resistors by 1 % in the worst direction."""
    r_low = (R3 + R5) * (1 + tol * R_TOL)
    r_high = R8 * (1 - tol * R_TOL)
    return vcc * r_low / (r_low + r_high)


def thresholds(r6, r7, r9, vcc, vf, vol, vled, tol=0, off=0.0):
    """Bus voltage thresholds (rising, falling) for one set of operating conditions."""
    vref = ref(vcc, tol) + off
    r6 *= 1 - tol * R_TOL
    r7 *= 1 + tol * R_TOL
    g = 1 / r6 + 1 / r7 + 1 / r9
    voh = vcc - vled
    vbe_rise = r6 * (vref * g - vol / r9)    # output low before the bus rises
    vbe_fall = r6 * (vref * g - voh / r9)    # output high before the bus falls
    return vbe_rise + 2 * vf, vbe_fall + 2 * vf


def typ_thresholds(r6, r7, r9):
    vcc = 7.5 - 0.65
    return thresholds(r6, r7, r9, vcc, 0.7, 0.2, 1.0)


def worst_thresholds(r6, r7, r9, vz=None):
    rises, falls, hysts = [], [], []
    vlo, vhi = vcc_e_range(vz)
    for vcc, vf, vol, vled, tol, off in itertools.product(
            (vlo, vhi), VF_D1, VOL_CMP, VLED_UA, (-1, 1), (-OFFSET, OFFSET)):
        r, f = thresholds(r6, r7, r9, vcc, vf, vol, vled, tol, off)
        rises.append(r)
        falls.append(f)
        hysts.append(r - f)
    return min(falls), max(rises), min(hysts), max(hysts)


def search() -> None:
    print("R6     R7     R9    rise  fall  hyst  (typical bus thresholds)")
    rows = []
    for r6, r7, r9 in itertools.product(BASIC, BASIC, BASIC):
        if r9 < 5 * r6:
            continue
        rise, fall = typ_thresholds(r6, r7, r9)
        centre, hyst = (rise + fall) / 2, rise - fall
        if 12.5 <= centre <= 13.0 and 0.5 <= hyst <= 1.0:
            rows.append((abs(centre - 12.75) + abs(hyst - 0.75) / 4, r6, r7, r9, rise, fall, hyst))
    for _, r6, r7, r9, rise, fall, hyst in sorted(rows)[:12]:
        print(f"{fmt_r(r6):6} {fmt_r(r7):6} {fmt_r(r9):5} {rise:5.2f} {fall:5.2f} {hyst:5.2f}")


# --- chosen values -----------------------------------------------------------------------------------
R2 = 4.7e3                  # 0805 (125 mW): 5.1k misses Iz >= 1 mA, 4.7k is < 50 % of the rating
I_VCCE = 4.5e-3             # VCC_E load at bus high: LM393 ~1 mA, R4 ~3 mA (comparator 1 low), R8 divider, U2 LED off
R6, R7, R9 = 220e3, 100e3, 2e6
VZ_VD2 = (7.12, 7.88)       # 1SMA4737A, 7.5 V 1 W, at Izt 34 mA (before the fee-free part swap: 1SMA4738A 8.2 V)
VZ_VD2_TYP = 7.5
ZZ_VD2 = 4.0                # dynamic impedance (ohm)
IZT_VD2 = 0.034
VCE_Q1 = (0.1, 0.4)         # MMBT2222A, Ic 100 mA, Ib ~2.5 mA
I_SHORT = 0.100             # assumed bus short-circuit current while sending 0


def report() -> None:
    print("== A1: R2 (VBUS_E -> Q2 base / VD3), R2 = %s" % fmt_r(R2))
    ib_q2 = I_VCCE / 75          # MMBT2222A hFE >= 75 at 10 mA
    vbus_e_24 = 24 - 2 * VF_D1[0]
    p_24 = (vbus_e_24 - VZ_VD3[0]) ** 2 / R2
    p_24_typ = (24 - 1.4 - 7.5) ** 2 / R2
    vbus_e_15 = 15 - 2 * VF_D1[1]
    iz_15 = (vbus_e_15 - VZ_VD3[1]) / R2 - ib_q2
    iz_15_typ = (15 - 1.4 - 7.5) / R2 - ib_q2
    print(f"  P(R2) at 24 V bus: worst {p_24 * 1e3:.1f} mW (Vf {VF_D1[0]}, Vz {VZ_VD3[0]}), typ {p_24_typ * 1e3:.1f} mW")
    print(f"  Iz(VD3) at 15 V bus: worst {iz_15 * 1e3:.2f} mA (Vf {VF_D1[1]}, Vz {VZ_VD3[1]}, Ib(Q2) {ib_q2 * 1e6:.0f} uA), "
          f"typ {iz_15_typ * 1e3:.2f} mA")
    print(f"  P(R2) / rating 0805 125 mW: {p_24 / 0.125 * 100:.0f} %")
    for r in (5.1e3, 4.7e3):
        print(f"  check {fmt_r(r)}: P {(vbus_e_24 - VZ_VD3[0]) ** 2 / r * 1e3:.1f} mW, "
              f"Iz {((vbus_e_15 - VZ_VD3[1]) / r - ib_q2) * 1e3:.2f} mA")
    print(f"  old R2 = 1k: P at 24 V worst {(vbus_e_24 - VZ_VD3[0]) ** 2 / 1e3 * 1e3:.0f} mW")
    p_clamp = (VZ_VD1[1] - VZ_VD3[0]) ** 2 / R2
    print(f"  VD1 27 V: starts conducting at VBUS_E >= {VZ_VD1[0]:.2f} V (bus >= {VZ_VD1[0] + 2 * VF_D1[0]:.2f} V); "
          f"old 24 V type: VBUS_E >= 22.80 V, a 24 V bus gives up to {24 - 2 * VF_D1[0]:.1f} V")
    print(f"  P(R2) while VD1 clamps at {VZ_VD1[1]:.2f} V: {p_clamp * 1e3:.0f} mW (0805, 125 mW)")

    print("\n== A1b: supply while this board sends a 0 (bus pulled to VD2 + Vce)")
    vlo_cc, _ = vcc_e_range()
    i_load = (vlo_cc - 0.7) / R4 + 1e-3 + vlo_cc / R1 + (vlo_cc - 1.24 - 0.4) / R10
    for label, vbus_e, hfe in (("worst (VD2 min, hFE 75)", VZ_VD2[0] + VCE_Q1[0], 75),
                               ("typ   (VD2 7.5 V, hFE 150)", VZ_VD2_TYP + 0.2, 150)):
        ib = i_load / hfe
        vb = min(vbus_e - ib * R2, VZ_VD3[1] if hfe == 75 else 7.5)
        iz = max(0.0, (vbus_e - vb) / R2 - ib)
        print(f"  {label}: VBUS_E {vbus_e:.2f} V, load {i_load * 1e3:.1f} mA, Ib(Q2) {ib * 1e6:.0f} uA, "
              f"base {vb:.2f} V, Iz(VD3) {iz * 1e3:.2f} mA, VCC_E {vb - 0.65:.2f} V, Vce(Q2) {vbus_e - vb + 0.65:.2f} V")
    print("  VD3 is starved while sending (C1 470 nF holds the base); VCC_E stays at about 6 V or more, the\n"
          "  comparator thresholds are ratiometric to VCC_E, REF is filtered by C2 (tau 5 ms)")

    print("\n== A3: RX threshold, comparator 2: R6 %s, R7 %s, R9 %s" % (fmt_r(R6), fmt_r(R7), fmt_r(R9)))
    vlo, vhi = vcc_e_range()
    print(f"  VCC_E {vlo:.2f}..{vhi:.2f} V, REF {ref(vlo, -1):.3f}..{ref(vhi, 1):.3f} V")
    rise, fall = typ_thresholds(R6, R7, R9)
    print(f"  typical: rising {rise:.2f} V, falling {fall:.2f} V, centre {(rise + fall) / 2:.2f} V, "
          f"hysteresis {rise - fall:.2f} V")
    lo, hi, hmin, hmax = worst_thresholds(R6, R7, R9)
    print(f"  worst case: switching between {lo:.2f} V (falling, min) and {hi:.2f} V (rising, max), "
          f"hysteresis {hmin:.2f}..{hmax:.2f} V")
    rise_old, fall_old = typ_thresholds(360e3, 100e3, 1.5e6)
    lo_c, hi_c, _, _ = worst_thresholds(R6, R7, R9, VZ_VD3_OLD)
    print(f"  with the 5 % zener BZT52C7V5S (before the review): {lo_c:.2f} .. {hi_c:.2f} V")
    lo_o, hi_o, hmin_o, hmax_o = worst_thresholds(360e3, 100e3, 1.5e6, VZ_VD3_OLD)
    print(f"  old (360k/100k/1.5M): typical rising {rise_old:.2f} V, falling {fall_old:.2f} V, "
          f"hysteresis {rise_old - fall_old:.2f} V; worst {lo_o:.2f}..{hi_o:.2f} V")

    print("\n== A4: TX low level, VD2 1SMA4737A (7.5 V, 1 W, SMA)")
    for label, vz, vce, vf, i in (("min (formula, Vf 0.5)", VZ_VD2[0], VCE_Q1[0], VF_D1[0], IZT_VD2),
                                  ("min (Vf 0.75 at 100 mA)", VZ_VD2[0], VCE_Q1[0], 0.75, I_SHORT),
                                  ("typ", VZ_VD2_TYP, 0.2, 0.75, 0.05),
                                  ("max (formula, Vf 0.9)", VZ_VD2[1], VCE_Q1[1], VF_D1[1], IZT_VD2),
                                  ("max incl. Zz at 100 mA", VZ_VD2[1], VCE_Q1[1], VF_D1[1], I_SHORT)):
        vz_i = vz + max(0.0, i - IZT_VD2) * ZZ_VD2
        print(f"  {label:26}: {vz_i + vce + 2 * vf:5.2f} V")
    for name, vz in (("BZT52C7V5S (v2.0)", (7.0, 7.9)), ("1SMA4738A 8.2 V (v2.1)", (7.79, 8.67)), ("MMSZ5239B 9.1 V", (8.65, 9.56))):
        print(f"  {name:26}: {vz[0] + 0.1 + 1.0:5.2f} .. {vz[1] + 0.4 + 1.8:5.2f} V (formula)")
    p_z = (VZ_VD2[1] + (I_SHORT - IZT_VD2) * ZZ_VD2) * I_SHORT
    print(f"  power at {I_SHORT * 1e3:.0f} mA: VD2 {p_z:.2f} W (1 W part), Q1 {VCE_Q1[1] * I_SHORT * 1e3:.0f} mW, "
          f"D1 {2 * VF_D1[1] * I_SHORT * 1e3:.0f} mW")
    ib_q1 = (vlo - 0.7) / R4
    print(f"  Q1 base current via R4 2.2k: >= {ib_q1 * 1e3:.2f} mA -> forced beta {I_SHORT / ib_q1:.0f} at 100 mA")

    print("\n== A6/A7: ESP side (3V3 = 3.2..3.4 V)")
    for rpu in (30e3, 45e3):
        v = 3.4 * 10e3 / (10e3 + rpu)
        print(f"  TX pin with internal pull-up {rpu / 1e3:.0f}k and R23 10k: {v:.2f} V at the pin "
              f"(old 100k: {3.4 * 100e3 / (100e3 + rpu):.2f} V)")
    i_u1 = (3.4 - 1.0) / 270
    i_tx = (3.4 - 1.6) / 1e3
    print(f"  GPIO TX current: U1 LED (270R) <= {i_u1 * 1e3:.1f} mA + TX LED (1k) <= {i_tx * 1e3:.1f} mA "
          f"+ R23 {3.4 / 10e3 * 1e3:.2f} mA = {(i_u1 + i_tx + 3.4e-4) * 1e3:.1f} mA")
    for name, vf, rs in (("TX red NCD0805R1", (1.6, 2.0, 2.6), 1e3),
                         ("RX yellow KT-0805Y", (1.8, 2.1, 2.4), R14)):
        drop = 0.2 if name.startswith("RX") else 0.0
        vals = [(v3 - v - drop) / rs * 1e3 for v3, v in ((3.4, vf[0]), (3.3, vf[1]), (3.2, vf[2]))]
        print(f"  {name} via {fmt_r(rs)}: {vals[0]:.2f} (best) / {vals[1]:.2f} (typ) / {vals[2]:.2f} (worst) mA")
    i_led_u2 = (vlo - 1.24 - 0.4) / R10
    ic_need = 3.4 / 10e3 + (3.4 - 1.8 - 0.2) / R14
    ctr_eff = CTR_MIN * CTR_DERATE
    print(f"  U2: LED current via R10 {fmt_r(R10)} >= {i_led_u2 * 1e3:.2f} mA, CTR min {CTR_MIN * 100:.0f} % x derating "
          f"{CTR_DERATE:.2f} (110 degC, ageing) = {ctr_eff * 100:.0f} % -> Ic up to {ctr_eff * i_led_u2 * 1e3:.2f} mA; "
          f"needed at RX low {ic_need * 1e3:.2f} mA (R11 + RX LED via {fmt_r(R14)}) "
          f"-> reserve x{ctr_eff * i_led_u2 / ic_need:.1f}, required CTR {ic_need / i_led_u2 * 100:.0f} %")
    i_u1 = (3.2 - 1.4) / 270
    ic_u1 = vhi / R1
    print(f"  U1: LED current >= {i_u1 * 1e3:.1f} mA -> Ic up to {ctr_eff * i_u1 * 1e3:.1f} mA; needed {ic_u1 * 1e3:.2f} mA "
          f"(VCC_E / R1 {fmt_r(R1)}) -> overdrive x{ctr_eff * i_u1 / ic_u1:.1f} (with 20k: x{ctr_eff * i_u1 / (vhi / 20e3):.0f})")
    i_old = (6.3 - 1.24 - 0.4) / 2.2e3
    need_old = 3.4 / 10e3 + (3.4 - 1.8 - 0.2) / 1e3
    print(f"  before the review (R10 2.2k, R14 1k): LED {i_old * 1e3:.2f} mA, needed {need_old * 1e3:.2f} mA "
          f"-> required CTR {need_old / i_old * 100:.0f} %, reserve x{ctr_eff * i_old / need_old:.1f}")


if __name__ == "__main__":
    if "--search" in sys.argv:
        search()
    else:
        report()
