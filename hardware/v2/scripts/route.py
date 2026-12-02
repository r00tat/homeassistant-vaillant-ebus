#!/usr/bin/env python3
"""Autoroute the board with Freerouting and import the result (run with KiCad's bundled Python).

Usage: route.py <freerouting.jar> [max_passes]

Reads kicad/ebus-c6-v2.dsn (from build_pcb.py), writes kicad/ebus-c6-v2.ses, imports it into
kicad/ebus-c6-v2.kicad_pcb, refills the zones and saves the board.
"""

import subprocess
import sys
from pathlib import Path

import pcbnew

V2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V2))
from scripts.parts import BOARD_H, BOARD_W, GAP_Y0, GAP_Y1, POWER_NETS, SUPPLY_NETS  # noqa: E402

KICAD = V2 / "kicad"
STEP = 2.0          # stitching grid (mm)
VIA_D, VIA_DRILL = 0.6, 0.3
CLEAR = 0.35        # clearance of a stitching via to any foreign object (mm)


def stitch_fragments(board) -> int:
    """Second pass: one via per filled zone fragment that has none yet (fine 0.2 mm search)."""
    count = 0
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        name = z.GetNetname()
        others = [o for o in board.Zones() if o.GetNetname() == name and not o.GetIsRuleArea()]
        for layer, other_layer in ((pcbnew.F_Cu, pcbnew.B_Cu), (pcbnew.B_Cu, pcbnew.F_Cu)):
            poly = z.GetFilledPolysList(layer)
            for i in range(poly.OutlineCount()):
                vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == name]
                if any(poly.Contains(v.GetPosition(), i) for v in vias):
                    continue
                bb = poly.Outline(i).BBox()
                step = pcbnew.FromMM(0.2)
                done = False
                yy = bb.GetY()
                while yy <= bb.GetBottom() and not done:
                    xx = bb.GetX()
                    while xx <= bb.GetRight() and not done:
                        c = pcbnew.VECTOR2I(xx, yy)
                        if poly.Contains(c, i) and any(o.HitTestFilledArea(other_layer, c) for o in others) \
                                and place_via(board, name, c):
                            count += 1
                            done = True
                        xx += step
                    yy += step
    return count


def fanout_fragments(board) -> int:
    """Third pass: for a via-free top-layer fragment, route its ground pad to a nearby via (B.Cu fill)."""
    import math

    count = 0
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        name = z.GetNetname()
        others = [o for o in board.Zones() if o.GetNetname() == name and not o.GetIsRuleArea()]
        poly = z.GetFilledPolysList(pcbnew.F_Cu)
        for i in range(poly.OutlineCount()):
            vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == name]
            if any(poly.Contains(v.GetPosition(), i) for v in vias):
                continue
            pads = [pad for fp in board.GetFootprints() for pad in fp.Pads()
                    if pad.GetNetname() == name and pad.IsOnLayer(pcbnew.F_Cu) and poly.Contains(pad.GetPosition(), i)]
            done = False
            for pad in pads:
                pc = pad.GetPosition()
                for r in (1.0, 1.3, 1.6, 2.0, 2.5):
                    for deg in range(0, 360, 20):
                        c = pcbnew.VECTOR2I(pc.x + pcbnew.FromMM(r * math.cos(math.radians(deg))),
                                            pc.y + pcbnew.FromMM(r * math.sin(math.radians(deg))))
                        if not any(o.HitTestFilledArea(pcbnew.B_Cu, c) for o in others):
                            continue
                        if not segment_clear(board, name, pc, c, 0.25, 0.2):
                            continue
                        if place_via(board, name, c):
                            t = pcbnew.PCB_TRACK(board)
                            t.SetStart(pc)
                            t.SetEnd(c)
                            t.SetWidth(pcbnew.FromMM(0.25))
                            t.SetLayer(pcbnew.F_Cu)
                            t.SetNet(board.FindNet(name))
                            board.Add(t)
                            t.thisown = 0
                            count += 1
                            done = True
                            break
                    if done:
                        break
                if done:
                    break
    return count


def segment_clear(board, net_name: str, a, b, width: float, clear: float, layer=None) -> bool:
    """True if a segment a-b on the layer (default F.Cu) does not collide with copper of other nets or keepouts."""
    layer = pcbnew.F_Cu if layer is None else layer
    seg = pcbnew.SHAPE_SEGMENT(a, b, pcbnew.FromMM(width))
    gap = pcbnew.FromMM(clear)
    for z in board.Zones():  # never through keepouts (antenna, isolation gap, mounting holes)
        if z.GetIsRuleArea() and z.Outline().Collide(seg, 0):
            return False
    items = [pad for fp in board.GetFootprints() for pad in fp.Pads()] + list(board.GetTracks())
    for item in items:
        if item.GetNetname() == net_name:
            continue
        if item.IsOnLayer(layer) and item.GetEffectiveShape(layer).Collide(seg, gap):
            return False
    return True


def ground_groups(board, net: str) -> list[list]:
    """Connected groups of zone fill fragments (layer, poly, index) of a net, largest group first.

    Fragments are joined through vias, tracks and pads of the net (union-find on geometric contact).
    """
    layers = (pcbnew.F_Cu, pcbnew.B_Cu)
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    frags = []
    for zi, z in enumerate(board.Zones()):
        if z.GetIsRuleArea() or z.GetNetname() != net:
            continue
        for layer in layers:
            poly = z.GetFilledPolysList(layer)
            for i in range(poly.OutlineCount()):
                key = ("Z", zi, layer, i)
                find(key)
                frags.append((key, layer, poly, i))
    items = [(("T", k), tr) for k, tr in enumerate(board.GetTracks()) if tr.GetNetname() == net]
    items += [(("P", k), pad) for k, pad in enumerate(pad for fp in board.GetFootprints() for pad in fp.Pads())
              if pad.GetNetname() == net]
    for key, it in items:
        find(key)
        pts = [it.GetStart(), it.GetEnd()] if it.GetClass() == "PCB_TRACK" else [it.GetPosition()]
        for fkey, layer, poly, i in frags:
            if it.IsOnLayer(layer) and any(poly.Contains(pt, i) for pt in pts):
                union(key, fkey)
    for n, (ka, a) in enumerate(items):
        for kb, b in items[n + 1:]:
            if any(a.IsOnLayer(lay) and b.IsOnLayer(lay) and a.GetEffectiveShape(lay).Collide(b.GetEffectiveShape(lay), 0)
                   for lay in layers):
                union(ka, kb)
    groups: dict = {}
    for fkey, layer, poly, i in frags:
        groups.setdefault(find(fkey), []).append((layer, poly, i))
    return sorted(groups.values(), key=lambda g: -sum(pl.Outline(i).Area() for _, pl, i in g))


def _add_track(board, net: str, a, b, layer, width: float = 0.3) -> None:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(a)
    t.SetEnd(b)
    t.SetWidth(pcbnew.FromMM(width))
    t.SetLayer(layer)
    t.SetNet(board.FindNet(net))
    board.Add(t)
    t.thisown = 0


def bridge_islands(board, nets=("GND", "GNDB"), reach: float = 8.0) -> int:
    """Join isolated ground pour groups to the main pour with the shortest clear 0.3 mm track.

    Per island fragment point (0.3 mm grid): a straight track on the same layer to the main pour, or a via at
    the point plus a track on the other layer. Repeats until no island is left or nothing helps.
    """
    added = 0
    filler = pcbnew.ZONE_FILLER(board)
    for _ in range(6):
        progress = False
        for net in nets:
            groups = ground_groups(board, net)
            for island in groups[1:]:
                if _try_bridge(board, net, island, groups[0], reach):
                    added += 1
                    progress = True
                    filler.Fill(board.Zones())
                    break  # groups changed, recompute
        if not progress:
            break
    return added


def _try_bridge(board, net, island, main, reach) -> bool:
    """Collect all bridge candidates (cheapest first) and place the first one that is clear."""
    import math

    cands = []
    for layer, poly, i in island:
        bb = poly.Outline(i).BBox()
        step = pcbnew.FromMM(0.3)
        y = bb.GetY()
        while y <= bb.GetBottom():
            x = bb.GetX()
            while x <= bb.GetRight():
                p0 = pcbnew.VECTOR2I(x, y)
                if poly.Contains(p0, i):
                    for deg in range(0, 360, 10):
                        for r10 in range(5, int(reach * 10) + 1, 3):
                            r = r10 / 10
                            q = pcbnew.VECTOR2I(p0.x + pcbnew.FromMM(r * math.cos(math.radians(deg))),
                                                p0.y + pcbnew.FromMM(r * math.sin(math.radians(deg))))
                            hit = [ml for ml, mpoly, mi in main if mpoly.Contains(q, mi)]
                            if hit:
                                if layer in hit:
                                    cands.append((r, p0, q, layer, False))
                                else:
                                    cands.append((r + 1.0, p0, q, hit[0], True))
                                break
                x += step
            y += step
    cands.sort(key=lambda c: c[0])
    for _, p0, q, layer, via in cands[:4000]:
        if not segment_clear(board, net, p0, q, 0.3, 0.2, layer):
            continue
        if via and not place_via(board, net, p0):
            continue
        _add_track(board, net, p0, q, layer)
        return True
    return False


def _hole(item) -> int:
    """Drill diameter of a via or a pad with a hole (internal units), else 0."""
    if item.GetClass() == "PCB_VIA":
        return item.GetDrillValue()  # GetDrill() is -1 for vias using the netclass drill (SES import)
    if item.GetClass() in ("PAD", "PCB_PAD") and item.HasHole():
        return item.GetDrillSizeX()
    return 0


def _dist(a, b) -> float:
    """Distance between board items or VECTOR2I points (pad positions can come back as untyped SWIG objects)."""
    import math

    def xy(o):
        return (o.x, o.y) if hasattr(o, "x") else (o.GetX(), o.GetY())

    (ax, ay), (bx, by) = xy(a), xy(b)
    return math.hypot(ax - bx, ay - by)


def place_via(board, net_name: str, center, via_d: float = 0.5, clear: float = 0.2) -> bool:
    """Small via (0.5/0.3 mm, 0.2 mm clearance) for zone fragments too small for the grid vias."""
    probe = pcbnew.SHAPE_CIRCLE(center, pcbnew.FromMM(via_d / 2))
    gap = pcbnew.FromMM(clear)
    for z in board.Zones():  # never into keepouts (antenna, isolation gap)
        if z.GetIsRuleArea() and z.Outline().Collide(center, pcbnew.FromMM(via_d / 2)):
            return False
    items = [pad for fp in board.GetFootprints() for pad in fp.Pads()] + list(board.GetTracks())
    for item in items:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if item.IsOnLayer(layer) and item.GetEffectiveShape(layer).Collide(probe, gap):
                return False
        # hole to hole >= 0.5 mm (DRC rule min_hole_to_hole), also against vias and holes of other nets
        hole = _hole(item)
        if hole and _dist(item, center) < (hole + pcbnew.FromMM(VIA_DRILL)) / 2 + pcbnew.FromMM(0.5):
            return False
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(center)
    via.SetWidth(pcbnew.FromMM(via_d))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
    via.SetNet(board.FindNet(net_name))
    board.Add(via)
    via.thisown = 0
    return True


def stitch(board, net_name: str, y0: float, y1: float) -> int:
    """Place ground stitching vias on a grid where both layers are filled with the given net."""
    net = board.FindNet(net_name)
    zones = [z for z in board.Zones() if z.GetNetname() == net_name]
    obstacles = []
    for fp in board.GetFootprints():
        obstacles += [pad for pad in fp.Pads()]
    obstacles += list(board.GetTracks())
    keepouts = [z for z in board.Zones() if z.GetIsRuleArea()]
    count = 0
    y = y0 + 1.5
    while y < y1 - 1.0:
        x = 1.5
        while x < BOARD_W - 1.0:
            center = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
            filled = all(any(z.HitTestFilledArea(layer, center) for z in zones)
                         for layer in (pcbnew.F_Cu, pcbnew.B_Cu))
            if filled and any(k.Outline().Collide(center, pcbnew.FromMM(VIA_D / 2 + 0.2)) for k in keepouts):
                filled = False
            if filled:
                probe = pcbnew.SHAPE_CIRCLE(center, pcbnew.FromMM(VIA_D / 2))
                gap = pcbnew.FromMM(CLEAR)
                hit = False
                for item in obstacles:
                    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                        if item.IsOnLayer(layer) and item.GetEffectiveShape(layer).Collide(probe, gap):
                            hit = True
                            break
                    if hit:
                        break
                if not hit:
                    via = pcbnew.PCB_VIA(board)
                    via.SetPosition(center)
                    via.SetWidth(pcbnew.FromMM(VIA_D))
                    via.SetDrill(pcbnew.FromMM(VIA_DRILL))
                    via.SetNet(net)
                    board.Add(via)
                    via.thisown = 0
                    obstacles.append(via)
                    count += 1
            x += STEP
        y += STEP
    return count
def widen_power(board, nets=POWER_NETS + SUPPLY_NETS, width: float = 0.5) -> int:
    """Freerouting necks power tracks down near pads; widen every such segment where clearance allows."""
    gap = pcbnew.FromMM(0.2)
    items = [pad for fp in board.GetFootprints() for pad in fp.Pads()] + list(board.GetTracks())
    count = 0
    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() not in nets or t.GetWidth() >= pcbnew.FromMM(width):
            continue
        layer = t.GetLayer()
        seg = pcbnew.SHAPE_SEGMENT(t.GetStart(), t.GetEnd(), pcbnew.FromMM(width))
        if any(i.GetNetname() != t.GetNetname() and i.IsOnLayer(layer)
               and i.GetEffectiveShape(layer).Collide(seg, gap) for i in items):
            continue
        t.SetWidth(pcbnew.FromMM(width))
        count += 1
    return count


def drop_close_ground_vias(board, min_gap: float = 0.5) -> int:
    """Remove GND/GNDB vias whose hole is closer than min_gap to another hole, plus their stub tracks.

    Freerouting ignores the hole-to-hole rule and may set a signal via next to a pre-placed ground-pad via;
    the later stitching passes reconnect the ground pad.
    """
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    holes = vias + [pad for fp in board.GetFootprints() for pad in fp.Pads() if pad.HasHole()]
    removed = 0
    for v in vias:
        if v.GetNetname() not in ("GND", "GNDB"):
            continue
        for h in holes:
            if h is v or (h.GetClass() == "PCB_VIA" and h.GetNetname() == v.GetNetname()):
                continue
            edge = _dist(h, v) - (_hole(h) + _hole(v)) / 2
            if edge < pcbnew.FromMM(min_gap):
                for t in list(board.GetTracks()):
                    if t.GetClass() == "PCB_TRACK" and t.GetNetname() == v.GetNetname() and \
                            v.GetPosition() in (t.GetStart(), t.GetEnd()):
                        board.Remove(t)
                holes.remove(v)
                board.Remove(v)
                removed += 1
                break
    return removed


PCB = KICAD / "ebus-c6-v2.kicad_pcb"
DSN = KICAD / "ebus-c6-v2.dsn"
SES = KICAD / "ebus-c6-v2.ses"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    jar, passes = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "40"
    SES.unlink(missing_ok=True)
    cmd = ["java", "-jar", jar, "-de", str(DSN), "-do", str(SES), "-mp", passes, "--gui.enabled=false"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    tail = [line for line in (res.stdout + res.stderr).splitlines() if "INFO" in line or "WARN" in line]
    print("\n".join(tail[-12:]))
    if not SES.exists():
        print("Freerouting produced no session file")
        return 1
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ImportSpecctraSES(board, str(SES)):
        print("SES import failed")
        return 1
    print(f"widened power segments: {widen_power(board)}")
    print(f"ground vias dropped (hole spacing): {drop_close_ground_vias(board)}")
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    added = stitch(board, "GND", 0.0, GAP_Y0) + stitch(board, "GNDB", GAP_Y1, BOARD_H)
    filler.Fill(board.Zones())
    added += stitch_fragments(board)
    filler.Fill(board.Zones())
    added += fanout_fragments(board)
    filler.Fill(board.Zones())
    print(f"stitching vias: {added}")
    bridges = bridge_islands(board)
    filler.Fill(board.Zones())
    islands = sum(len(ground_groups(board, n)) - 1 for n in ("GND", "GNDB"))
    print(f"island bridges: {bridges}, isolated ground groups left: {islands}")
    board.Save(str(PCB))
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    print(f"imported: {len(tracks)} track segments, {len(vias)} vias")
    return 0


if __name__ == "__main__":
    sys.exit(main())
