#!/usr/bin/env python3
"""Generate BOM and CPL (pick & place) CSV files for the xyzroe eBus-TTL adapter.

Input:  hardware/reference/xyzroe-ibom-pcbdata.json (pcbdata extracted from the project's iBOM.html)
Output: docs/v1/manufacturing/pcba-bom.csv, pcba-cpl.csv (generic, all parts incl. THT)
        docs/v1/manufacturing/pcba-bom-jlc.csv, pcba-cpl-jlc.csv  (JLCPCB upload format, SMD only)

All files describe the parts actually assigned and assembled by JLCPCB in a real v1 order (Dec 2026)
including the rotation correction of D1 made by the JLC engineer. The MPN of the original
xyzroe design is kept in the generic BOM as reference.

Coordinates: iBOM uses EasyEDA canvas units (10 mil = 0.254 mm, Y pointing down).
They are converted to the absolute Gerber coordinate system (mm, Y up), verified against
the connector drill holes in Drill_PTH_Through.DRL.
"""

import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "manufacturing"
PCBDATA = BASE.parents[2] / "hardware" / "reference" / "xyzroe-ibom-pcbdata.json"

UNIT_MM = 0.254
# Board outline corner in iBOM units (from edges svgpath) and in Gerber mm (from GKO)
IBOM_MIN_X, IBOM_MAX_Y = 4047.559, 3217.9689
GERBER_MIN_X, GERBER_MIN_Y = 6.99998, 50.29989

# Original design per iBOM value: value -> (original MPN, package, mount)
ORIGINAL = {
    "BC817": ("BC817", "SOT-23", "SMD"),
    "20kΩ": ("20k 0603", "0603", "SMD"),
    "51kΩ": ("51k 0603", "0603", "SMD"),
    "360kΩ": ("360k 0603", "0603", "SMD"),
    "100kΩ": ("100k 0603", "0603", "SMD"),
    "1.5MΩ": ("1.5M 0603", "0603", "SMD"),
    "2.2kΩ": ("2.2k 0603", "0603", "SMD"),
    "10kΩ": ("10k 0603", "0603", "SMD"),
    "270Ω": ("270R 0603", "0603", "SMD"),
    "1kΩ": ("1k 0603", "0603", "SMD"),
    "PDZ7.5B,115": ("PDZ7.5B,115", "SOD-323", "SMD"),
    "SZMMSZ24T1G": ("SZMMSZ24T1G", "SOD-123", "SMD"),
    "LTV357T-B": ("LTV-357T-B", "SOP-4", "SMD"),
    "LM2903DT": ("LM2903DT", "SOIC-8", "SMD"),
    "470nF": ("470nF 0805", "0805", "SMD"),
    "100nF": ("100nF 0603", "0603", "SMD"),
    "RED": ("LED red 0805", "0805", "SMD"),
    "GREEN": ("LED green 0805", "0805", "SMD"),
    "ABS10_C190798": ("ABS10 (LCSC C190798)", "ABS (SMD-4, 5.0x4.4 mm)", "SMD"),
    "XY2500R-C-5.08-2P": ("XY2500R-C-5.08-2P", "THT", "THT"),
    "1X4 HEADER": ("Pin header 1x4", "THT", "THT"),
}

# Parts as assembled by JLCPCB (real v1 order, Dec 2026), data from lcsc.com:
# LCSC -> (manufacturer, MPN, description)
ORDERED = {
    "C13967": ("Samsung Electro-Mechanics", "CL21B474KBFNNNE", "Capacitor 470nF 50V X7R 10%"),
    "C14663": ("Yageo", "CC0603KRX7R9BB104", "Capacitor 100nF 50V X7R 10%"),
    "C42406051": ("R+O", "ABS10", "Bridge rectifier 1000V 1A"),
    "C2146": ("JSCJ", "S8050 J3Y", "NPN transistor 25V 500mA, hFE 200-350 (replaces BC817)"),
    "C4184": ("UNI-ROYAL", "0603WAF2002T5E", "Resistor 20k 1% 0.1W"),
    "C21190": ("UNI-ROYAL", "0603WAF1001T5E", "Resistor 1k 1% 0.1W"),
    "C23196": ("UNI-ROYAL", "0603WAF5102T5E", "Resistor 51k 1% 0.1W"),
    "C4190": ("UNI-ROYAL", "0603WAF2201T5E", "Resistor 2.2k 1% 0.1W"),
    "C23146": ("UNI-ROYAL", "0603WAF3603T5E", "Resistor 360k 1% 0.1W"),
    "C25803": ("UNI-ROYAL", "0603WAF1003T5E", "Resistor 100k 1% 0.1W"),
    "C4172": ("UNI-ROYAL", "0603WAF1504T5E", "Resistor 1.5M 1% 0.1W"),
    "C25804": ("UNI-ROYAL", "0603WAF1002T5E", "Resistor 10k 1% 0.1W"),
    "C22966": ("UNI-ROYAL", "0603WAF2700T5E", "Resistor 270R 1% 0.1W"),
    "C2297": ("Hubei KENTO Elec", "KT-0805G", "LED green 0805"),
    "C84256": ("NATIONSTAR", "NCD0805R1", "LED red 0805"),
    "C42432283": ("ISOMICRON", "ICPL-356-50CEAXW", "Optocoupler phototransistor, CTR 200-400%"),
    "C19077432": ("R+O", "MMSZ5252B", "Zener diode 24V 500mW"),
    "C19077444": ("R+O", "BZT52C7V5S", "Zener diode 7.5V 200mW"),
    "C7955": ("onsemi", "LM393DR2G", "Dual comparator, 0-70 °C (replaces LM2903)"),
}

# Hand-soldered THT parts (not assembled by JLC): value -> (manufacturer, MPN, description)
THT = {
    "XY2500R-C-5.08-2P": ("Xinya (alt. Phoenix Contact 1729128)", "XY2500R-C-5.08-2P",
                          "Screw terminal 2-pin, 5.08 mm pitch"),
    "1X4 HEADER": ("(equivalent allowed)", "Pin header 1x4", "Pin header 1x4, 2.54 mm, straight"),
}

# LCSC parts per designator as ordered (from the JLC order BOM)
JLC_LCSC = {
    "C1": "C13967", "C2": "C14663", "D1": "C42406051", "Q1": "C2146", "Q2": "C2146",
    "R1": "C4184", "R2": "C21190", "R3": "C23196", "R4": "C4190", "R5": "C23196",
    "R6": "C23146", "R7": "C25803", "R8": "C25803", "R9": "C4172", "R10": "C4190",
    "R11": "C25804", "R12": "C22966", "R13": "C22966", "R14": "C22966",
    "RX": "C2297", "TX": "C84256", "U1": "C42432283", "U2": "C42432283",
    "VD1": "C19077432", "VD2": "C19077444", "VD3": "C19077444", "Y1": "C7955",
}

# iBOM values that are part names (not electrical values); replaced by the ordered MPN
PART_NAME_VALUES = {"BC817", "LTV357T-B", "SZMMSZ24T1G", "PDZ7.5B,115", "LM2903DT", "ABS10_C190798"}

# Rotation corrections confirmed by the JLC engineer (placement review 02.12.2026).
# D1: the model of C42406051 is rotated 90 deg against the EasyEDA footprint (iBOM: 90 deg);
# 0 deg gives the correct orientation (- top left at GND*, + top right, ~ towards X1).
ROTATION_OVERRIDE = {"D1": 0}


def natural_key(ref: str):
    prefix = ref.rstrip("0123456789")
    num = ref[len(prefix):]
    return (prefix, int(num) if num else 0)


def to_gerber(x: float, y: float) -> tuple[float, float]:
    return (
        round(GERBER_MIN_X + (x - IBOM_MIN_X) * UNIT_MM, 3),
        round(GERBER_MIN_Y + (IBOM_MAX_Y - y) * UNIT_MM, 3),
    )


def ascii_value(value: str) -> str:
    """ASCII-only values (some BOM importers choke on the ohm sign)."""
    out = value.replace("Ω", "")
    if out != value and out[-1].isdigit():
        out += "R"
    return out.replace("ABS10_C190798", "ABS10")


def main() -> None:
    data = json.loads(PCBDATA.read_text(encoding="utf-8"))

    bom_rows = []
    for count, value, _, refs, _ in data["bom"]["both"]:
        orig_mpn, package, mount = ORIGINAL[value]
        designators = sorted((r[0] for r in refs), key=natural_key)
        if mount == "SMD":
            lcsc_set = {JLC_LCSC[d] for d in designators}
            assert len(lcsc_set) == 1, f"different LCSC parts in one BOM line: {designators}"
            lcsc = lcsc_set.pop()
            manufacturer, mpn, desc = ORDERED[lcsc]
            if value in PART_NAME_VALUES:
                value = mpn  # semiconductors: the value is the part name, use the ordered one
        else:
            lcsc = ""
            manufacturer, mpn, desc = THT[value]
        bom_rows.append({
            "designators": ",".join(designators), "count": count, "value": ascii_value(value),
            "manufacturer": manufacturer, "mpn": mpn, "desc": desc, "package": package,
            "mount": mount, "lcsc": lcsc, "orig_mpn": orig_mpn,
        })
    bom_rows.sort(key=lambda r: natural_key(r["designators"].split(",")[0]))

    with (BASE / "pcba-bom.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Designator", "Quantity", "Value", "Manufacturer", "Manufacturer Part Number",
                         "Description", "Package", "Mount", "LCSC Part #", "Original Design Part"])
        for r in bom_rows:
            writer.writerow([r["designators"], r["count"], r["value"], r["manufacturer"], r["mpn"],
                             r["desc"], r["package"], r["mount"], r["lcsc"], r["orig_mpn"]])

    cpl_rows = []
    for fp in data["footprints"]:
        xs = [p["pos"][0] for p in fp["pads"]]
        ys = [p["pos"][1] for p in fp["pads"]]
        # Center of the pad extents = body center (robust for SOT-23 etc.)
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        gx, gy = to_gerber(cx, cy)
        layer = "Top" if fp["layer"] == "F" else "Bottom"
        rot = ROTATION_OVERRIDE.get(fp["ref"], int(fp["bbox"]["angle"]) % 360)
        cpl_rows.append([fp["ref"], f"{gx:.3f}", f"{gy:.3f}", layer, rot])
    cpl_rows.sort(key=lambda r: natural_key(r[0]))

    with (BASE / "pcba-cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation"])
        writer.writerows(cpl_rows)

    # JLCPCB format: SMD only (THT parts are soldered by hand)
    with (BASE / "pcba-bom-jlc.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Comment", "Designator", "Footprint", "Manufacturer Part", "LCSC Part #"])
        for r in bom_rows:
            if r["mount"] == "SMD":
                writer.writerow([r["value"], r["designators"], r["package"], r["mpn"], r["lcsc"]])

    smd_refs = {d for r in bom_rows if r["mount"] == "SMD" for d in r["designators"].split(",")}
    with (BASE / "pcba-cpl-jlc.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, gx, gy, layer, rot in cpl_rows:
            if ref in smd_refs:
                writer.writerow([ref, f"{gx}mm", f"{gy}mm", layer, rot])

    print(f"BOM lines: {len(bom_rows)}, parts: {sum(r['count'] for r in bom_rows)}, "
          f"CPL entries: {len(cpl_rows)}")


if __name__ == "__main__":
    main()
