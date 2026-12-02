import sys
from pathlib import Path

import pytest

V2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2))

from scripts.parts import PARTS  # noqa: E402

LIB = V2 / "kicad" / "lib" / "ebus_c6_v2.pretty"


def test_refs_unique():
    refs = [p.ref for p in PARTS]
    assert len(refs) == len(set(refs))


def test_every_part_has_lcsc():
    assert [p.ref for p in PARTS if not p.lcsc and p.mount != "TP"] == []


@pytest.mark.skipif(not LIB.exists(), reason="footprints not fetched yet")
def test_footprints_exist():
    missing = [p.ref for p in PARTS if not p.footprint or not (LIB / f"{p.footprint}.kicad_mod").exists()]
    assert missing == []
