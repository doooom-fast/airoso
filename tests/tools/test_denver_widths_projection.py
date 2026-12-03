"""tracks/denver-grand-prix/source/widths/widths.py reads the DRAPP aerial through a projection ONLY.

The track's lon/lat are NAD83(2011) written down as WGS 84 (the lidar's and the tiles' own datum; the registration audit
of 2026-12-03). 'EPSG:4326' -> 'EPSG:2232' let PROJ choose the datum operation: the null shift on a machine without
PROJ's grids, a grid shift (us_noaa_cohpgn.tif) on one with them, so the same reader could place the aerial differently
on another machine. The reader now names EPSG:6318 -> EPSG:6428, which has no datum step to choose, and the numbers it
gives are the ones widths.json was read with. Plain ``test_*`` for tests/run_tests.py."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = (ROOT / "tracks" / "denver-grand-prix" / "source" / "widths" / "widths.py").read_text(encoding="utf-8")
# what 'EPSG:4326' -> 'EPSG:2232' gave on the Mac that made widths.json (PROJ 9.8.1, no grids), at the track's origin
ORIGIN_LONLAT = (-104.9849, 39.7401)
ORIGIN_FTUS = (3144856.540428303, 1694871.8619216415)


def _crs():
    m = re.search(r"^DRAPP_CRS = \('(EPSG:\d+)', '(EPSG:\d+)'\)$", SRC, re.M)
    assert m, "widths.py no longer declares DRAPP_CRS"
    return m.group(1), m.group(2)


def test_the_reader_names_its_projection():
    assert _crs() == ("EPSG:6318", "EPSG:6428")
    calls = re.findall(r"Transformer\.from_crs\(([^)]*)\)", SRC)
    assert calls == ["*DRAPP_CRS, always_xy=True"], calls        # one transformer, and it is the declared one
    assert "'EPSG:4326'" not in SRC.split("DRAPP_CRS = ")[1], "a WGS 84 source CRS lets PROJ choose a datum shift"


def test_the_projection_has_no_datum_step_and_gives_the_numbers_widths_json_was_read_with():
    try:
        from pyproj import Transformer
        from pyproj.transformer import TransformerGroup
    except Exception:
        return
    src, dst = _crs()
    g = TransformerGroup(src, dst, always_xy=True)
    assert len(g.transformers) == 1 and not g.unavailable_operations, "more than one operation to choose from"
    t = Transformer.from_crs(src, dst, always_xy=True)
    for word in ("gridshift", "helmert", "molodensky", "deformation"):
        assert word not in t.definition, t.definition
    assert "proj=lcc" in t.definition and "ellps=GRS80" in t.definition and "xy_out=us-ft" in t.definition
    x, y = t.transform(*ORIGIN_LONLAT)
    assert abs(x - ORIGIN_FTUS[0]) < 1e-6 and abs(y - ORIGIN_FTUS[1]) < 1e-6, (x, y)
