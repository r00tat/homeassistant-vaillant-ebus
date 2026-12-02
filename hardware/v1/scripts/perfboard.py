#!/usr/bin/env python3
"""Perfboard (Lochraster) layout for the THT version of the eBUS interface.

Netlist follows the xyzroe eBus-TTL adapter schematic (verified against the iBOM nets).
Parts are placed by hand on a 2.54 mm grid; connections on the solder side are routed
automatically (Dijkstra with turn penalty), never crossing each other or foreign pins.
Connections that cannot be routed become insulated jumper wires on the component side.

Output: hardware/v1/images/perfboard.svg (component side view) and a text report on stdout.
"""

import heapq
import itertools
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "images" / "perfboard.svg"
COLS, ROWS = 27, 19  # 68 x 48 mm, fits a 70 x 50 mm perfboard (landscape)
GAP_COL = 18.5  # isolation gap between bus side (cols <= 17) and ESP side (cols >= 20)

# part: (kind, label, {pin: (col,row)})
PARTS = {
    # --- ESP side (right) ---
    "X2": ("header", "ESP", {"GND": (26, 7), "RX": (26, 8), "TX": (26, 9), "3V3": (26, 10)}),
    "R11": ("res", "10k", {1: (23, 9), 2: (23, 5)}),
    "R14": ("res", "270", {1: (25, 5), 2: (25, 1)}),
    "LRX": ("led", "green", {"A": (24, 1), "K": (23, 1)}),
    "R12": ("res", "270", {1: (22, 10), 2: (22, 14)}),
    "R13": ("res", "270", {1: (24, 11), 2: (24, 15)}),
    "LTX": ("led", "red", {"A": (24, 17), "K": (25, 17)}),
    # optocouplers bridge the gap: bus side col 17, ESP side col 20
    "U2": ("dip4", "PC817 RX", {"A": (17, 2), "K": (17, 3), "C": (20, 2), "E": (20, 3)}),
    "U1": ("dip4", "PC817 TX", {"C": (17, 14), "E": (17, 15), "A": (20, 14), "K": (20, 15)}),
    # --- bus side (left) ---
    "X1": ("terminal", "eBUS", {1: (0, 8), 2: (0, 10)}),
    "D1": ("bridge", "DB107", {"~1": (2, 8), "~2": (2, 10), "+": (5, 8), "-": (5, 10)}),
    "VD1": ("zener", "24V", {"K": (6, 7), "A": (6, 11)}),
    "R2": ("res", "1k", {1: (7, 0), 2: (7, 4)}),
    "Q2": ("to92", "BC337", {"C": (8, 2), "B": (9, 2), "E": (10, 2)}),
    "VD3": ("zener", "7V5", {"K": (8, 6), "A": (8, 10)}),
    "C1": ("cap", "470n", {1: (9, 6), 2: (9, 8)}),
    "VD2": ("zener", "7V5", {"K": (3, 13), "A": (3, 17)}),
    "Q1": ("to92", "BC337", {"C": (4, 16), "B": (5, 16), "E": (6, 16)}),
    "R4": ("res", "2k2", {1: (10, 11), 2: (10, 15)}),
    "R6": ("res", "360k", {1: (12, 0), 2: (12, 4)}),
    "R10": ("res", "2k2", {1: (14, 1), 2: (16, 1)}),
    # LM393, notch left: bottom row pins 1-4 (left->right), top row pins 8-5 (left->right)
    "Y1": ("dip8", "LM393", {8: (13, 7), 7: (14, 7), 6: (15, 7), 5: (16, 7),
                             1: (13, 10), 2: (14, 10), 3: (15, 10), 4: (16, 10)}),
    "R9": ("res", "1M5", {1: (16, 5), 2: (14, 5)}),
    "R8": ("res", "100k", {1: (11, 3), 2: (11, 7)}),
    "R7": ("res", "100k", {1: (17, 7), 2: (17, 11)}),
    "R5": ("res", "51k", {1: (12, 8), 2: (12, 12)}),
    "C2": ("cap", "100n", {1: (11, 9), 2: (11, 11)}),
    "R3": ("res", "51k", {1: (15, 12), 2: (15, 16)}),
    "R1": ("res", "20k", {1: (14, 13), 2: (14, 17)}),
}

NETS = {
    # logic side
    "3V3": ["X2.3V3", "R11.1", "R14.1"],
    "RX": ["X2.RX", "R11.2", "U2.C", "LRX.K"],
    "RX_LED": ["R14.2", "LRX.A"],
    "TX": ["X2.TX", "R12.1", "R13.1"],
    "TX_LED": ["R13.2", "LTX.A"],
    "TX_OPTO": ["R12.2", "U1.A"],
    "GND": ["X2.GND", "U2.E", "U1.K", "LTX.K"],
    # bus side
    "VBUS": ["D1.+", "VD1.K", "R2.1", "Q2.C", "R6.1", "VD2.K"],
    "GNDB": ["D1.-", "VD1.A", "VD3.A", "C1.2", "Q1.E", "R1.2", "R3.2", "R7.2", "C2.2", "Y1.4"],
    "QB": ["Q2.B", "R2.2", "VD3.K", "C1.1"],
    "VCC": ["Q2.E", "Y1.8", "R4.1", "R8.1", "R10.1", "U1.C"],
    "OUT1": ["Y1.1", "Q1.B", "R4.2"],
    "IN1M": ["Y1.2", "R1.1", "U1.E"],
    "IN1P": ["Y1.3", "R3.1", "R5.2"],
    "N": ["Y1.6", "R8.2", "R5.1", "C2.1"],
    "IN2P": ["Y1.5", "R6.2", "R7.1", "R9.1"],
    "OUT2": ["Y1.7", "R9.2", "U2.K"],
    "U2A": ["R10.2", "U2.A"],
    "QC": ["Q1.C", "VD2.A"],
    "BUS1": ["X1.1", "D1.~1"],
    "BUS2": ["X1.2", "D1.~2"],
}

COLORS = {
    "3V3": "#e53935", "RX": "#1e88e5", "TX": "#fb8c00", "GND": "#000000", "RX_LED": "#90caf9",
    "TX_LED": "#ffcc80", "TX_OPTO": "#ffb74d", "VBUS": "#c62828", "GNDB": "#424242", "QB": "#8e24aa",
    "VCC": "#d81b60", "OUT1": "#00897b", "IN1M": "#3949ab", "IN1P": "#7cb342", "N": "#6d4c41",
    "IN2P": "#00acc1", "OUT2": "#5e35b1", "U2A": "#f06292", "QC": "#827717", "BUS1": "#ff7043",
    "BUS2": "#ffa726",
}


def pin_pos(ref: str) -> tuple[int, int]:
    part, pin = ref.split(".", 1)
    pins = PARTS[part][2]
    key = int(pin) if pin.isdigit() else pin
    return pins[key]


LOGIC_NETS = {"3V3", "RX", "RX_LED", "TX", "TX_LED", "TX_OPTO", "GND"}


def allowed(net: str, col: int) -> bool:
    """Keep the isolation gap free: bus nets left of it, ESP nets right of it."""
    return col >= 20 if net in LOGIC_NETS else col <= 17


def route(start_set: set, target: tuple, occupied: dict, net: str):
    """Dijkstra from target to any point of start_set, avoiding foreign points."""
    best = {}
    heap = [(0, target, None, [target])]
    while heap:
        cost, (c, r), d, path = heapq.heappop(heap)
        if (c, r) in start_set and (c, r) != target:
            return path
        if best.get(((c, r), d), 1e9) <= cost:
            continue
        best[((c, r), d)] = cost
        for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nc, nr = c + nd[0], r + nd[1]
            if not (0 <= nc < COLS and 0 <= nr < ROWS) or not allowed(net, nc):
                continue
            owner = occupied.get((nc, nr))
            if owner is not None and owner != net:
                continue
            step = 1 + (0.6 if d is not None and d != nd else 0)
            heapq.heappush(heap, (cost + step, (nc, nr), nd, path + [(nc, nr)]))
    return None


def route_all(order, pin_owner):
    occupied = dict(pin_owner)
    wires, jumpers = [], []
    for name in order:
        pins = [pin_pos(r) for r in NETS[name]]
        tree = {pins[0]}
        for p in pins[1:]:
            path = route(tree, p, occupied, name)
            if path is None:
                nearest = min(tree, key=lambda t: abs(t[0] - p[0]) + abs(t[1] - p[1]))
                jumpers.append((name, p, nearest))
                tree.add(p)
                continue
            for pt in path:
                occupied[pt] = name
                tree.add(pt)
            wires.append((name, path))
    length = sum(len(w[1]) for w in wires)
    return len(jumpers), length, wires, jumpers


def main() -> None:
    pin_owner = {}
    for name, pins in NETS.items():
        for ref in pins:
            p = pin_pos(ref)
            if p in pin_owner:
                raise SystemExit(f"hole {p} used twice ({pin_owner[p]} / {name})")
            pin_owner[p] = name
    all_pins = set(pin_owner)
    for part, (_, _, pins) in PARTS.items():
        for pin, p in pins.items():
            if p not in all_pins:
                raise SystemExit(f"{part}.{pin} at {p} is in no net")

    names = list(NETS)
    best, best_x2 = None, None
    x2_rows = [5, 6, 7, 8]
    base_x2 = dict(PARTS["X2"][2])
    # try every pin order of the ESP header (wiring to the ESP is free anyway)
    for perm in itertools.permutations(["GND", "RX", "TX", "3V3"]):
        PARTS["X2"][2].clear()
        PARTS["X2"][2].update({pin: (26, row) for pin, row in zip(perm, x2_rows)})
        owner = {k: v for k, v in pin_owner.items() if k not in base_x2.values()}
        for pin, pos in PARTS["X2"][2].items():
            owner[pos] = pin
        rng = random.Random(42)
        for i in range(120):
            order = sorted(names, key=lambda n: len(NETS[n])) if i == 0 else rng.sample(names, len(names))
            result = route_all(order, owner)
            if best is None or result[:2] < best[:2]:
                best, best_x2 = result, dict(PARTS["X2"][2])
    PARTS["X2"][2].clear()
    PARTS["X2"][2].update(best_x2)
    n_jump, length, wires, jumpers = best
    print("X2 order (top->bottom):", sorted(best_x2, key=lambda k: best_x2[k][1]))
    render(wires, jumpers)
    print(f"routed segments: {len(wires)}, wire holes: {length}, jumpers: {n_jump}")
    for name, a, b in jumpers:
        print(f"  jumper {name}: {a} -> {b}")


def render(wires, jumpers) -> None:
    s = 20  # px per hole
    m = 40
    w, h = COLS * s + 2 * m, ROWS * s + 2 * m + 120

    def xy(p):
        return m + p[0] * s, m + p[1] * s

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
           f'<rect x="{m - s / 2}" y="{m - s / 2}" width="{COLS * s}" height="{ROWS * s}" rx="6" '
           f'fill="#e8c88a" stroke="#a07a3a"/>']
    # isolation gap between bus side (cols <= 17) and ESP side (cols >= 20)
    gx = m + GAP_COL * s
    out.append(f'<line x1="{gx}" y1="{m - s / 2}" x2="{gx}" y2="{m + (ROWS - 0.5) * s}" '
               f'stroke="#c62828" stroke-dasharray="6 4" stroke-width="1.5"/>')
    out.append(f'<text x="{m}" y="{m - s / 2 - 8}" font-size="12" fill="#c62828">'
               f'eBUS side (GND*) - component side, traces = solder side seen through</text>')
    out.append(f'<text x="{m + 20 * s}" y="{m - s / 2 - 8}" font-size="12" fill="#c62828">ESP side (GND)</text>')
    for c in range(COLS):
        for r in range(ROWS):
            x, y = xy((c, r))
            out.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#ffffff" stroke="#b08a4a" stroke-width="1"/>')
    # wires (solder side, seen through the board)
    for name, path in wires:
        pts = " ".join(f"{xy(p)[0]},{xy(p)[1]}" for p in path)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{COLORS[name]}" stroke-width="5" '
                   f'stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')
    for name, a, b in jumpers:
        (x1, y1), (x2, y2) = xy(a), xy(b)
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{COLORS[name]}" stroke-width="3" '
                   f'stroke-dasharray="7 4"/>')
    # parts
    for ref, (kind, label, pins) in PARTS.items():
        pts = [xy(p) for p in pins.values()]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs) - 7, max(xs) + 7, min(ys) - 7, max(ys) + 7
        if kind in ("res", "zener", "cap", "led") and len(pts) == 2:
            (ax, ay), (bx, by) = pts
            out.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#555" stroke-width="2"/>')
            cx, cy = (ax + bx) / 2, (ay + by) / 2
            vertical = ax == bx
            length = abs(by - ay) if vertical else abs(bx - ax)
            bw, bh = (12, length * 0.55) if vertical else (length * 0.55, 12)
            if kind == "led":
                bw, bh = 15, 15
            fill = {"res": "#f5deb3", "zener": "#ff8a80", "cap": "#ffe082", "led": "#ffffff"}[kind]
            if kind == "led":
                fill = "#66bb6a" if label == "green" else "#ef5350"
            out.append(f'<rect x="{cx - bw / 2}" y="{cy - bh / 2}" width="{bw}" height="{bh}" rx="3" '
                       f'fill="{fill}" stroke="#333"/>')
            if kind == "led":  # mark the cathode pin
                kx, ky = xy(pins["K"])
                out.append(f'<text x="{kx + 4}" y="{ky - 5}" font-size="8" fill="#b71c1c" '
                           f'font-weight="bold">K</text>')
            if kind == "zener":  # cathode band
                kx, ky = xy(pins["K"])
                bx2 = cx + (kx - cx) * 0.4
                by2 = cy + (ky - cy) * 0.4
                if vertical:
                    out.append(f'<rect x="{cx - 6}" y="{by2 - 2}" width="12" height="4" fill="#222"/>')
                else:
                    out.append(f'<rect x="{bx2 - 2}" y="{cy - 6}" width="4" height="12" fill="#222"/>')
            tx, ty = (cx + 9, cy + 4) if vertical else (cx, cy - 9)
            anchor = "start" if vertical else "middle"
            out.append(f'<text x="{tx}" y="{ty}" font-size="9" text-anchor="{anchor}" font-weight="bold">'
                       f'{ref}</text>')
            out.append(f'<text x="{tx}" y="{ty + 9}" font-size="8" text-anchor="{anchor}" fill="#444">'
                       f'{label}</text>')
        else:
            out.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="4" '
                       f'fill="#37474f" fill-opacity="0.18" stroke="#263238" stroke-width="1.5"/>')
            out.append(f'<text x="{(x0 + x1) / 2}" y="{(y0 + y1) / 2 + 3}" font-size="9" text-anchor="middle" '
                       f'font-weight="bold">{ref} {label}</text>')
            for pin, p in pins.items():
                px, py = xy(p)
                out.append(f'<text x="{px + 4}" y="{py - 4}" font-size="7" fill="#b71c1c">{pin}</text>')
    # pin dots on top
    for _, _, pins in PARTS.values():
        for p in pins.values():
            x, y = xy(p)
            out.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="#333"/>')
    # legend
    lx, ly = m - s / 2, m + ROWS * s + 10
    out.append(f'<text x="{lx}" y="{ly}" font-size="11" font-weight="bold">Nets (dashed = insulated '
               f'jumper wire on the component side)</text>')
    for i, name in enumerate(NETS):
        x = lx + (i % 7) * 75
        y = ly + 18 + (i // 7) * 16
        out.append(f'<rect x="{x}" y="{y - 8}" width="16" height="6" fill="{COLORS[name]}"/>')
        out.append(f'<text x="{x + 22}" y="{y}" font-size="10">{name}</text>')
    out.append("</svg>")
    OUT.write_text("".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
