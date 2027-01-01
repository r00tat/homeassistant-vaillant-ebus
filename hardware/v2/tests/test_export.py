"""Consistency of the generated JLC files (run scripts/export.py first)."""

import csv
import zipfile
from pathlib import Path

import pytest

from scripts.parts import ASSEMBLED as PARTS

OUT = Path(__file__).resolve().parent.parent / "manufacturing"
BOM = OUT / "ebus-c6-v2.3-bom-jlc.csv"
CPL = OUT / "ebus-c6-v2.3-cpl-jlc.csv"
ZIP = OUT / "ebus-c6-v2.3-gerber.zip"

pytestmark = pytest.mark.skipif(not BOM.exists(), reason="run scripts/export.py first")


def test_bom_cpl_parts_same_refs():
    bom_refs = [r for row in csv.DictReader(BOM.open()) for r in row["Designator"].split(",")]
    cpl_refs = [row["Designator"] for row in csv.DictReader(CPL.open())]
    part_refs = sorted(p.ref for p in PARTS)
    assert sorted(bom_refs) == part_refs
    assert sorted(cpl_refs) == part_refs


def test_bom_lcsc_matches_parts():
    lcsc = {p.ref: p.lcsc for p in PARTS}
    for row in csv.DictReader(BOM.open()):
        for ref in row["Designator"].split(","):
            assert row["JLCPCB Part #"] == lcsc[ref], ref


def test_vd1_rotated_for_jlc_pin_order():
    # JLC part C22395561: pin 1 = anode, so 90 deg on the board must be 270 deg in the CPL (cathode at the bottom)
    rot = {row["Designator"]: float(row["Rotation"]) for row in csv.DictReader(CPL.open())}
    assert {p.ref: (p.lcsc, p.rot) for p in PARTS}["VD1"] == ("C22395561", 90)
    assert rot["VD1"] == 270


def test_all_parts_on_top():
    assert {row["Layer"] for row in csv.DictReader(CPL.open())} == {"Top"}


def test_gerber_zip_complete():
    names = set(zipfile.ZipFile(ZIP).namelist())
    for suffix in (".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gm1", "PTH.drl", "NPTH.drl"):
        assert any(n.endswith(suffix) for n in names), suffix


def test_solder_hole_footprints_not_ordered():
    bom_refs = {r for row in csv.DictReader(BOM.open()) for r in row["Designator"].split(",")}
    cpl_refs = {row["Designator"] for row in csv.DictReader(CPL.open())}
    for ref in ("X1", "J2", "TP1", "TP9"):
        assert ref not in bom_refs and ref not in cpl_refs, ref


def test_one_bom_line_per_lcsc():
    lcsc = [row["JLCPCB Part #"] for row in csv.DictReader(BOM.open())]
    assert len(lcsc) == len(set(lcsc))


def test_bom_cpl_columns():
    assert next(csv.reader(BOM.open())) == ["Comment", "Designator", "Footprint", "JLCPCB Part #"]
    assert next(csv.reader(CPL.open())) == ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]


def test_bom_line_has_one_designator_prefix():
    # JLC v2.1: "LED1,RX" was not auto-selected ("There may be multiple types of parts ...")
    for row in csv.DictReader(BOM.open()):
        prefixes = {r.rstrip("0123456789") for r in row["Designator"].split(",")}
        assert len(prefixes) == 1, row["Designator"]
