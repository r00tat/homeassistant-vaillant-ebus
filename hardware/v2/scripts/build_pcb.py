#!/usr/bin/env python3
"""Build the eBUS-C6 v2.3 board with the KiCad pcbnew API (run with KiCad's bundled Python).

Creates kicad/ebus-c6-v2.kicad_pcb from parts.py and netlist.py: outline, mounting holes, footprints,
nets, zones, keepouts, silkscreen. Exports kicad/ebus-c6-v2.dsn for Freerouting.
"""

import sys
from pathlib import Path

import pcbnew

V2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V2))
from scripts.netlist import NETS  # noqa: E402
from scripts.parts import (PARTS, BOARD_W, BOARD_H, GAP_Y0, GAP_Y1, ANT_RECT, HOLES, HOLE_KEEPOUT_D,  # noqa: E402
                           POWER_NETS, SUPPLY_NETS)

KICAD = V2 / "kicad"
LIB = KICAD / "lib" / "ebus_c6_v2.pretty"
SYS_FP = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
PCB = KICAD / "ebus-c6-v2.kicad_pcb"
DSN = KICAD / "ebus-c6-v2.dsn"


KEEP = []  # keep SWIG proxies of board items alive


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def pt(x: float, y: float) -> "pcbnew.VECTOR2I":
    return pcbnew.VECTOR2I(mm(x), mm(y))


def add_outline(board, w: float, h: float, r: float = 1.5) -> None:
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    def arc(center, start, angle):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(pt(*center))
        s.SetStart(pt(*start))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    seg((r, 0), (w - r, 0))
    seg((w, r), (w, h - r))
    seg((w - r, h), (r, h))
    seg((0, h - r), (0, r))
    arc((w - r, r), (w - r, 0), 90)
    arc((w - r, h - r), (w, h - r), 90)
    arc((r, h - r), (r, h), 90)
    arc((r, r), (0, r), 90)


def add_zone(board, net, layers, poly, priority=0, rule_area=False):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    outline = z.Outline()
    outline.NewOutline()
    for x, y in poly:
        outline.Append(mm(x), mm(y))
    if rule_area:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(net)
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
    board.Add(z)
    return z


def add_text(board, text, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0.0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(max(0.15, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


PROJECT = {
    "meta": {"filename": "ebus-c6-v2.kicad_pro", "version": 3},
    "board": {"design_settings": {
        "rules": {  # JLCPCB 2-layer capabilities with some margin
            "min_track_width": 0.127, "min_clearance": 0.1, "min_via_diameter": 0.45,
            "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.075, "min_hole_to_hole": 0.5,
            "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_text_height": 0.8,
            "min_text_thickness": 0.15, "min_silk_clearance": 0.0,
        },
    }},
    "net_settings": {
        "classes": [
            {"name": "Default", "clearance": 0.2, "track_width": 0.3, "via_diameter": 0.6, "via_drill": 0.3,
             "priority": 2147483647},
            # TX current path VBUS_E -> VD2 -> Q1 -> GNDB, the bus input and the USB/3V3 supply: >= 0.5 mm
            {"name": "Power", "clearance": 0.2, "track_width": 0.5, "via_diameter": 0.8, "via_drill": 0.4,
             "priority": 0},
            {"name": "Supply", "clearance": 0.2, "track_width": 0.5, "via_diameter": 0.6, "via_drill": 0.3,
             "priority": 1},
        ],
        "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in POWER_NETS]
        + [{"netclass": "Supply", "pattern": n} for n in SUPPLY_NETS],
    },
}


def write_project() -> None:
    import json
    (KICAD / "ebus-c6-v2.kicad_pro").write_text(json.dumps(PROJECT, indent=2) + "\n")
    # project-local library tables so KiCad finds the EasyEDA footprints and symbols
    (KICAD / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "ebus_c6_v2")(type "KiCad")'
        '(uri "${KIPRJMOD}/lib/ebus_c6_v2.pretty")(options "")(descr "EasyEDA parts (easyeda2kicad)"))\n)\n')
    (KICAD / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "ebus_c6_v2")(type "KiCad")'
        '(uri "${KIPRJMOD}/lib/ebus_c6_v2.kicad_sym")(options "")(descr "EasyEDA parts (easyeda2kicad)"))\n)\n')


def ground_vias(board, nets) -> int:
    """One via plus short track next to every ground pad of two-pad parts and optocouplers.

    Done before autorouting, so every ground pad reaches the B.Cu pour no matter how the router cuts up
    the F.Cu pour (small top-layer islands were the recurring DRC problem).
    """
    import math
    from scripts.route import place_via

    count = 0
    for fp in list(board.GetFootprints()):
        pads = list(fp.Pads())
        two_pad = len(pads) == 2
        opto = fp.GetReference() in ("U1", "U2", "U4")  # v2.2: U4 GND pin is boxed in by USB/5 V tracks
        if not (two_pad or opto):
            continue
        for pad in pads:
            net = pad.GetNetname()
            if net not in ("GND", "GNDB"):
                continue
            pc = pad.GetPosition()
            if two_pad:
                other = pads[1] if pad is pads[0] else pads[0]
                axis = math.atan2(pc.y - other.GetPosition().y, pc.x - other.GetPosition().x)
            else:
                axis = math.radians(-fp.GetOrientationDegrees())
            for off in (0, 90, -90, 45, -45, 180):
                ang = axis + math.radians(off)
                done = False
                for r in (1.0, 1.25, 1.5):
                    c = pcbnew.VECTOR2I(pc.x + mm(r * math.cos(ang)), pc.y + mm(r * math.sin(ang)))
                    if place_via(board, net, c):
                        t = pcbnew.PCB_TRACK(board)
                        t.SetStart(pc)
                        t.SetEnd(c)
                        t.SetWidth(mm(0.3))
                        t.SetLayer(pcbnew.F_Cu)
                        t.SetNet(nets[net])
                        board.Add(t)
                        t.thisown = 0
                        KEEP.append(t)
                        count += 1
                        done = True
                        break
                if done:
                    break
    return count


def add_ebus_labels(board) -> None:
    """Pin description of the eBUS solder holes X1 (pin 1/2 both go to the rectifier D1, polarity free)."""
    x1 = next(p for p in PARTS if p.ref == "X1")
    h = BOARD_H
    for text, x, y, size, layer in (
            ("eBUS  any polarity", x1.x + 1.2, x1.y - 3.6, 0.8, pcbnew.F_SilkS),
            ("+", x1.x - 2.54, x1.y - 2.1, 1.0, pcbnew.F_SilkS),    # pin 1 (BUS_A), above its hole
            ("-", x1.x + 2.54, x1.y - 2.1, 1.0, pcbnew.F_SilkS),    # pin 2 (BUS_B), above its hole
            ("eBUS (X1): any polarity", BOARD_W / 2, h - 6.0, 0.8, pcbnew.B_SilkS)):
        add_text(board, text, x, y, size, layer)


def set_metadata(board) -> None:
    """Library nicknames on footprints (schematic parity) and board-only mounting holes."""
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H") and ref[1:].isdigit():
            fp.SetBoardOnly(True)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        else:
            fp.SetFPID(pcbnew.LIB_ID("ebus_c6_v2", fp.GetFPID().GetLibItemName().wx_str()))


def main() -> None:
    write_project()
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = mm(0.127)  # JLC 2-layer minimum (router necks down at fine-pitch pads)
    ds.m_MinClearance = mm(0.2)
    ds.m_ViasMinSize = mm(0.45)  # JLC: 0.3 mm drill / 0.45 mm pad
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_CopperEdgeClearance = mm(0.3)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.3))
    nc.SetClearance(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))
    ns = ds.m_NetSettings
    power = pcbnew.NETCLASS("Power")
    power.SetTrackWidth(mm(0.5))
    power.SetClearance(mm(0.2))
    power.SetViaDiameter(mm(0.8))
    power.SetViaDrill(mm(0.4))
    power.thisown = 0
    ns.SetNetclass("Power", power)
    for name in POWER_NETS:
        ns.SetNetclassPatternAssignment(name, "Power")
    supply = pcbnew.NETCLASS("Supply")
    supply.SetTrackWidth(mm(0.5))
    supply.SetClearance(mm(0.2))
    supply.SetViaDiameter(mm(0.6))
    supply.SetViaDrill(mm(0.3))
    supply.thisown = 0
    ns.SetNetclass("Supply", supply)
    for name in SUPPLY_NETS:
        ns.SetNetclassPatternAssignment(name, "Supply")

    add_outline(board, BOARD_W, BOARD_H)

    # nets
    nets = {}
    for name in NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    pad_net = {pad: net for net, pads in NETS.items() for pad in pads}

    # footprints
    for p in PARTS:
        fp = pcbnew.FootprintLoad(str(LIB), p.footprint)
        if fp is None:
            raise SystemExit(f"footprint not found: {p.footprint}")
        fp.SetReference(p.ref)
        fp.SetValue(p.value)
        fp.SetPosition(pt(p.x, p.y))
        fp.SetOrientationDegrees(p.rot)
        fp.SetField("LCSC Part", p.lcsc) if hasattr(fp, "SetField") else None
        ref = fp.Reference()
        ref.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref.SetTextThickness(mm(0.15))
        ref.SetVisible(False)  # dense board: refs go to the assembly drawing, not the silkscreen
        if p.mount == "HOLES":
            fp.Models().clear()  # only the plated holes are used, nothing is assembled
            for item in list(fp.GraphicalItems()):  # outline of the unused terminal block
                if item.GetLayer() in (pcbnew.F_SilkS, pcbnew.F_Fab, pcbnew.F_CrtYd):
                    fp.Remove(item)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        if p.mount == "TP":  # bare test pad, nothing assembled
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
            fp.Value().SetVisible(False)
        if p.ref == "J1":
            fp.SetLocalClearance(mm(0.1))  # 0.5 mm pitch USB-C pads, JLC can do 0.1 mm
        board.Add(fp)
        fp.thisown = 0  # the board owns the footprint; avoid Python freeing it on reassignment
        KEEP.append(fp)
        for pad in fp.Pads():
            num = pad.GetNumber()
            key = (p.ref, num)
            if key in pad_net:
                pad.SetNet(nets[pad_net[key]])
            elif p.ref == "U3" and num == "":
                # thermal vias of the module ground pad: no paste in the holes (solder wicking), tented below
                pad.SetNet(nets["GND"])
                ls = pcbnew.LSET()
                for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask):
                    ls.AddLayer(layer)
                pad.SetLayerSet(ls)
            elif p.ref == "J1" and num == "":
                # locating pegs of the USB-C receptacle: plain non-plated holes
                pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
                pad.SetLayerSet(pad.UnplatedHoleMask())

    # mounting holes M3, 3.5 mm from the edges (bottom pair inside the eBUS area: NPTH, no copper)
    for i, (x, y) in enumerate(HOLES, 1):
        hole = pcbnew.FootprintLoad(str(SYS_FP / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        hole.SetReference(f"H{i}")
        hole.SetPosition(pt(x, y))
        hole.Reference().SetVisible(False)
        board.Add(hole)
        hole.thisown = 0
        KEEP.append(hole)

    w, h = BOARD_W, BOARD_H
    both = (pcbnew.F_Cu, pcbnew.B_Cu)
    # ground pours: GND on the ESP side, GNDB on the bus side
    e = 0.5  # inset from the board edge
    add_zone(board, nets["GND"], both, [(e, e), (w - e, e), (w - e, GAP_Y0), (e, GAP_Y0)])
    add_zone(board, nets["GNDB"], both, [(e, GAP_Y1), (w - e, GAP_Y1), (w - e, h - e), (e, h - e)])
    # antenna keepout (no copper on any layer under and around the antenna at the left edge)
    ax0, ay0, ax1, ay1 = ANT_RECT
    add_zone(board, None, both, [(ax0, ay0), (ax1, ay0), (ax1, ay1), (ax0, ay1)], rule_area=True)
    # isolation gap: no tracks, vias or pours (optocoupler pads are allowed)
    add_zone(board, None, both, [(0, GAP_Y0), (w, GAP_Y0), (w, GAP_Y1), (0, GAP_Y1)], rule_area=True)

    # mounting holes: no copper (tracks, vias, pours) under the screw head or washer on both layers,
    # so a metal screw cannot reach GND or GNDB through damaged solder mask
    import math
    for x, y in HOLES:
        r = HOLE_KEEPOUT_D / 2
        circle = [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in range(0, 360, 10)]
        add_zone(board, None, both, circle, rule_area=True)

    print(f"ground pad vias: {ground_vias(board, nets)}")

    # silkscreen
    add_ebus_labels(board)
    add_text(board, "eBUS-C6 v2.3", w / 2, GAP_Y1 + 1.0, 0.8, pcbnew.B_SilkS)
    add_text(board, "USB-C 5V", w / 2, 9.5, 0.8, pcbnew.B_SilkS)
    add_text(board, "ISOLATION", 13.2, (GAP_Y0 + GAP_Y1) / 2, 0.8)
    add_text(board, "eBUS-C6 v2.3  CC BY-NC-SA 4.0", w / 2, h - 9.5, 0.8, pcbnew.B_SilkS)
    add_text(board, "based on xyzroe eBus-TTL", w / 2, h - 8.2, 0.8, pcbnew.B_SilkS)
    add_text(board, "GPIO3=RX GPIO2=TX(inv)", w / 2 - 3.0, 30.0, 0.8, pcbnew.B_SilkS)
    add_text(board, "GPIO10=LED GPIO6/7=I2C", w / 2 - 3.0, 31.6, 0.8, pcbnew.B_SilkS)
    add_text(board, "GPIO18=TX LED(inv) GPIO19=RX LED", w / 2 - 3.0, 33.2, 0.8, pcbnew.B_SilkS)
    for text, x, y, size, rot in SILK_LABELS:
        add_text(board, text, x, y, size, rot=rot)

    set_metadata(board)
    board.Save(str(PCB))
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(str(PCB))
    if not pcbnew.ExportSpecctraDSN(board, str(DSN)):
        raise SystemExit("DSN export failed")
    print(f"saved {PCB.name}, {DSN.name}; footprints: {len(PARTS)}, nets: {len(NETS)}")


from scripts.parts import SILK_LABELS  # noqa: E402

if __name__ == "__main__":
    main()
