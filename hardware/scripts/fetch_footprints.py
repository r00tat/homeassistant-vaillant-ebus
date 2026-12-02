#!/usr/bin/env python3
"""Fetch footprints, symbols and 3D models for all LCSC parts via easyeda2kicad.

Usage: fetch_footprints.py <path to easyeda2kicad executable>

Writes kicad/lib/ebus_c6_v2.{pretty,kicad_sym,3dshapes} and kicad/lib/footprints.json
(LCSC number -> footprint name), which parts.py loads.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

V2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V2))
from scripts.parts import PARTS  # noqa: E402

LIB = V2 / "kicad" / "lib" / "ebus_c6_v2"
MAP = V2 / "kicad" / "lib" / "footprints.json"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    exe = sys.argv[1]
    LIB.parent.mkdir(parents=True, exist_ok=True)
    mapping = json.loads(MAP.read_text()) if MAP.exists() else {}
    for code in sorted({p.lcsc for p in PARTS if p.lcsc}):  # test pads have no LCSC number
        if code in mapping:
            continue
        res = subprocess.run([exe, "--full", "--overwrite", f"--lcsc_id={code}", "--output", str(LIB)],
                             capture_output=True, text=True, cwd=LIB.parent)
        out = res.stdout + res.stderr
        match = re.search(r"Footprint name:\s*(\S+)", out)
        if not match:
            print(f"{code}: no footprint\n{out}")
            return 1
        mapping[code] = match.group(1)
        model = "no 3D model" if "No 3D model" in out else "3D ok"
        print(f"{code}\t{match.group(1)}\t{model}")
    MAP.write_text(json.dumps(mapping, indent=1, sort_keys=True) + "\n")
    # easyeda2kicad writes absolute 3D model paths; make them project-relative (project lives in kicad/)
    shapes = str(LIB.parent / "ebus_c6_v2.3dshapes")
    for mod in (LIB.parent / "ebus_c6_v2.pretty").glob("*.kicad_mod"):
        text = mod.read_text(encoding="utf-8")
        if shapes in text:
            mod.write_text(text.replace(shapes, "${KIPRJMOD}/lib/ebus_c6_v2.3dshapes"), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
