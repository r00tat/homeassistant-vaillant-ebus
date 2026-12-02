#!/usr/bin/env python3
"""Render top and bottom view of the xyzroe eBus-TTL PCB as SVG from the iBOM pcbdata.

Output: docs/v1/images/pcb-view.svg (top and bottom side next to each other, bottom mirrored).
"""

import json
from pathlib import Path

V1 = Path(__file__).resolve().parent.parent
REPO = V1.parent.parent
DATA = json.loads((REPO / "hardware" / "reference" / "xyzroe-ibom-pcbdata.json").read_text(encoding="utf-8"))

MINX, MINY, MAXX, MAXY = 4047.559, 3049.859, 4107.4014, 3217.9689  # board outline
W, H = MAXX - MINX, MAXY - MINY
PAD = 6
GAP = 30
SCALE = 4  # px per unit (unit = 0.254 mm)

BOARD, ZONE, TRACK, PADC, SILK = "#1f5f2e", "#2d7a3a", "#c8a24a", "#d9d9d9", "#ffffff"


def shape_svg(obj: dict, color: str) -> str:
    """Render a track/zone/silkscreen object."""
    path = obj.get("svgpath") or obj.get("_svgpath")
    if obj.get("type") == "polygon" or ("width" not in obj and "thickness" not in obj and path):
        return f'<path d="{path}" fill="{color}" fill-rule="evenodd"/>'
    width = float(obj.get("thickness") or obj.get("width") or 0.5)
    if path:
        return (f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" '
                f'stroke-linecap="round" stroke-linejoin="round"/>')
    if "start" in obj and "end" in obj:
        (x1, y1), (x2, y2) = obj["start"], obj["end"]
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                f'stroke-width="{width}" stroke-linecap="round"/>')
    return ""


def pad_svg(pad: dict) -> str:
    out = []
    if pad.get("polygon"):
        pts = " ".join(f"{p['x']:.3f},{p['y']:.3f}" for p in pad["polygon"])
        out.append(f'<polygon points="{pts}" fill="{PADC}"/>')
    else:
        x, y = pad["pos"]
        out.append(f'<circle cx="{x}" cy="{y}" r="{max(pad["size"]) / 2}" fill="{PADC}"/>')
    if pad.get("type") == "th":
        x, y = pad["pos"]
        out.append(f'<circle cx="{x}" cy="{y}" r="{max(pad.get("drillsize", [1, 1])) / 2}" fill="#111"/>')
    return "".join(out)


def side_svg(layer: str, offset_x: float, mirror: bool) -> str:
    transform = (f"translate({offset_x + MAXX + MINX},0) scale(-1,1)" if mirror
                 else f"translate({offset_x},0)")
    parts = [f'<g transform="{transform}">',
             f'<rect x="{MINX}" y="{MINY}" width="{W}" height="{H}" rx="1.5" fill="{BOARD}" '
             f'stroke="#0b2e14" stroke-width="0.6"/>']
    parts += [shape_svg(z, ZONE) for z in DATA["zones"][layer]]
    parts += [shape_svg(t, TRACK) for t in DATA["tracks"][layer]]
    for fp in DATA["footprints"]:
        parts += [pad_svg(p) for p in fp["pads"] if layer in p["layers"]]
    # iBOM mixes value/footprint texts into the top silkscreen; drop all top texts and
    # label the parts with their reference designator instead.
    parts += [shape_svg(d, SILK) for d in DATA["drawings"]["silkscreen"][layer]
              if not (layer == "F" and d.get("type") == "text")]
    if layer == "F":
        for fp in DATA["footprints"]:
            xs = [p["pos"][0] for p in fp["pads"]]
            ys = [p["pos"][1] for p in fp["pads"]]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            parts.append(f'<text x="{cx}" y="{cy + 1}" font-size="3" text-anchor="middle" '
                         f'fill="#ffeb3b" stroke="#000" stroke-width="0.25" paint-order="stroke" '
                         f'font-weight="bold">{fp["ref"]}</text>')
    parts.append("</g>")
    return "".join(parts)


def main() -> None:
    total_w = 2 * W + GAP + 2 * PAD
    total_h = H + 2 * PAD + 14
    vb_x, vb_y = MINX - PAD, MINY - PAD - 10
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb_x} {vb_y} {total_w} {total_h}" '
        f'width="{total_w * SCALE:.0f}" height="{total_h * SCALE:.0f}" '
        f'font-family="Helvetica, Arial, sans-serif">',
        f'<rect x="{vb_x}" y="{vb_y}" width="{total_w}" height="{total_h}" fill="#f4f4f4"/>',
        f'<text x="{MINX + W / 2}" y="{MINY - 4}" font-size="5" text-anchor="middle">Top (components)</text>',
        f'<text x="{MINX + W + GAP + W / 2}" y="{MINY - 4}" font-size="5" text-anchor="middle">'
        f'Bottom (seen from below)</text>',
        side_svg("F", 0, False),
        side_svg("B", W + GAP, True),
        f'<text x="{MINX + W + GAP / 2}" y="{MAXY + 5}" font-size="3.5" text-anchor="middle" fill="#555">'
        f'15.2 x 42.7 mm - xyzroe eBus-TTL adapter Rev 1.0 (CC BY-NC-SA 4.0)</text>',
        "</svg>",
    ]
    (V1 / "images" / "pcb-view.svg").write_text("".join(svg), encoding="utf-8")
    print("written", V1 / "images" / "pcb-view.svg")


if __name__ == "__main__":
    main()
