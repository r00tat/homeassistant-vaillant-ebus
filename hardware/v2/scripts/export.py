#!/usr/bin/env python3
"""Export manufacturing data and images for the eBUS-C6 v2.2 board (system python3, calls kicad-cli).

Outputs:
  manufacturing/ebus-c6-v2.2-gerber.zip   Gerbers + Excellon drill files (JLCPCB upload)
  manufacturing/ebus-c6-v2.2-bom-jlc.csv  JLC BOM: Comment, Designator, Footprint, JLCPCB Part #
  manufacturing/ebus-c6-v2.2-cpl-jlc.csv  JLC CPL: Designator, Mid X, Mid Y, Layer, Rotation
  manufacturing/ebus-c6-v2.2-bom.csv      generic BOM with values, footprints, mount type
  manufacturing/drc.json, erc.json      check reports
  images/top.png, bottom.png, 3d.png
"""

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

V2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V2))
from scripts.parts import ASSEMBLED as PARTS  # noqa: E402  (BOM/CPL only for assembled parts)

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
KICAD = V2 / "kicad"
PCB = KICAD / "ebus-c6-v2.kicad_pcb"
SCH = KICAD / "ebus-c6-v2.kicad_sch"
OUT = V2 / "manufacturing"
IMG = V2 / "images"
NAME = "ebus-c6-v2.2"
LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"


def run(*args: str) -> None:
    res = subprocess.run([KCLI, *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"kicad-cli {' '.join(args[:3])} failed:\n{res.stdout}\n{res.stderr}")


def gerbers() -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        run("pcb", "export", "gerbers", "-o", tmp, "-l", LAYERS, "--subtract-soldermask", str(PCB))
        run("pcb", "export", "drill", "-o", tmp, "--format", "excellon", "-u", "mm",
            "--excellon-zeros-format", "decimal", "--excellon-separate-th", str(PCB))
        files = sorted(p for p in Path(tmp).iterdir() if p.is_file() and p.suffix != ".gbrjob")
        target = OUT / f"{NAME}-gerber.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                zf.write(f, f.name)
        print(f"{target.name}: {', '.join(f.name for f in files)}")
        return target


def positions() -> dict[str, tuple[float, float, float, str]]:
    """Footprint centres from kicad-cli (mm, Y up as JLC expects), keyed by reference."""
    with tempfile.TemporaryDirectory() as tmp:
        pos = Path(tmp) / "pos.csv"
        run("pcb", "export", "pos", "-o", str(pos), "--format", "csv", "--units", "mm", "--side", "both", str(PCB))
        rows = list(csv.DictReader(pos.open()))
    return {r["Ref"]: (float(r["PosX"]), float(r["PosY"]), float(r["Rot"]), r["Side"]) for r in rows}


def bom_and_cpl() -> None:
    pos = positions()
    missing = [p.ref for p in PARTS if p.ref not in pos]
    if missing:
        raise SystemExit(f"no position for {missing}")

    # one line per LCSC number: JLC unticks parts that several BOM lines match ("Multiple lines in the
    # BOM have been matched to the same part"), e.g. LED1+LED2, SW1+SW2, U1+U2. Each line uses one designator
    # prefix: "LED1,RX" was not auto-selected in v2.1 ("There may be multiple types of parts ...")
    groups: dict[str, list] = defaultdict(list)
    for p in PARTS:
        groups[p.lcsc].append(p)

    def comment(ps) -> str:
        values = list(dict.fromkeys(p.value for p in ps))
        return values[0] if len(values) == 1 else " / ".join(values)

    def ref_key(ref: str):
        head = ref.rstrip("0123456789")
        tail = ref[len(head):]
        return head, int(tail) if tail else 0

    with (OUT / f"{NAME}-bom-jlc.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for lcsc, ps in sorted(groups.items(), key=lambda kv: ref_key(kv[1][0].ref)):
            refs = ",".join(sorted((p.ref for p in ps), key=ref_key))
            w.writerow([comment(ps), refs, ps[0].footprint, lcsc])

    with (OUT / f"{NAME}-bom.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Quantity", "Value", "Footprint", "Mount", "LCSC Part #"])
        for lcsc, ps in sorted(groups.items(), key=lambda kv: ref_key(kv[1][0].ref)):
            refs = ",".join(sorted((p.ref for p in ps), key=ref_key))
            w.writerow([refs, len(ps), comment(ps), ps[0].footprint, ps[0].mount, lcsc])

    with (OUT / f"{NAME}-cpl-jlc.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in sorted(PARTS, key=lambda p: ref_key(p.ref)):
            x, y, rot, side = pos[p.ref]
            layer = "Top" if side.lower().startswith("top") else "Bottom"
            w.writerow([p.ref, f"{x:.4f}mm", f"{y:.4f}mm", layer, f"{(rot + p.jlc_rot) % 360:g}"])
    print(f"BOM: {len(groups)} lines, CPL: {len(PARTS)} parts")


def checks() -> None:
    run("pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(OUT / "drc.json"), str(PCB))
    run("sch", "erc", "--format", "json", "--severity-all", "-o", str(OUT / "erc.json"), str(SCH))
    drc = json.loads((OUT / "drc.json").read_text())
    erc = json.loads((OUT / "erc.json").read_text())
    errors = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
    unconnected = drc.get("unconnected_items", [])
    # benign parity notes: unused pins (schematic names them unconnected-(...), board has no net)
    # and the unnumbered thermal vias of the ESP32 module ground pad
    parity = [v for v in drc.get("schematic_parity", [])
              if "unconnected-(" not in v.get("description", "")
              and not any("PTH pad [GND] of U3" in i.get("description", "") for i in v.get("items", []))]
    erc_v = [v for s in erc.get("sheets", []) for v in s.get("violations", [])]
    warnings = [v for v in drc.get("violations", []) if v.get("severity") == "warning"]
    print(f"DRC: {len(errors)} errors, {len(warnings)} warnings, {len(unconnected)} unconnected, "
          f"{len(parity)} parity issues; ERC: {len(erc_v)} violations")
    for v in parity:
        print("  parity:", v.get("type"), v.get("description"))
    if errors or unconnected or erc_v or parity:
        raise SystemExit("checks failed")


def renders() -> None:
    common = ["--quality", "high", "--background", "opaque", "--preset", "follow_pcb_editor"]
    run("pcb", "render", "-o", str(IMG / "top.png"), "--side", "top", "-w", "1200", "-h", "2400",
        "--zoom", "0.95", *common, str(PCB))
    run("pcb", "render", "-o", str(IMG / "bottom.png"), "--side", "bottom", "-w", "1200", "-h", "2400",
        "--zoom", "0.95", *common, str(PCB))
    run("pcb", "render", "-o", str(IMG / "3d.png"), "-w", "2000", "-h", "1500", "--rotate", "-40,0,-30",
        "--perspective", "--floor", *common, str(PCB))
    print("renders: top.png, bottom.png, 3d.png")


def main() -> int:
    if shutil.which(KCLI) is None and not Path(KCLI).exists():
        raise SystemExit(f"kicad-cli not found: {KCLI}")
    OUT.mkdir(exist_ok=True)
    IMG.mkdir(exist_ok=True)
    checks()
    gerbers()
    bom_and_cpl()
    renders()
    return 0


if __name__ == "__main__":
    sys.exit(main())
