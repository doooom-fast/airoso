"""Denver GP buildings: carry the source roofprints' HOLES into the plan's cache.

    python tracks/denver-grand-prix/source/buildings/carry_holes.py tracks/denver-grand-prix <source-hole-geometries.geojson>

The 11-25 pass wrote the cache in the buildings-cache schema, which keeps a polygon's OUTER ring only. DRCOG's 2024
roofprints have inner rings: a podium's cutout where its tower stands, a courtyard, a light well. PLAYBOX Codex restored
them from DRCOG's feature service by OBJECTID (bridge request 70; its source-hole-geometries.geojson: one Polygon per
affected cache row, exterior first, then its holes, WGS84 AS SERVED). This script writes them into the AS-SERVED cache
(drcog.cache.served.json, the frame they were fetched in) as data; register_drcog.py then takes them to the track frame
with the outer rings, into drcog.cache.json:

    row["holes"]   the inner rings, [[lon, lat], ...] each, open (no repeated closing point), 7 decimals as "geom" is

and records where they came from in drcog.holes.provenance.json (the restoration's file and its sha256, the counts, and
the check made here). Nothing else in a row changes, and a row without holes gets no key. Before a ring is taken:
  - its OBJECTID must be a cache row and its Building_ID that row's building in drcog.table.json;
  - the restoration's exterior must be the cache's outer ring (intersection over union at least OUTER_IOU_MIN);
  - every hole must lie inside that outer ring.
Any miss stops the script and nothing is written.

tools/plan_buildings.py does not read "holes" (plan_denver.py still writes the same buildings.json), and
tools/author_bespoke_blend.py stands an outer ring only: a polygon with a hole is roofed over where its hole is. Until
the author can build a hole, a measured block holds such a polygon (tools/measured_massing.py).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.geometry.projection import _meters_per_degree  # noqa: E402

OUTER_IOU_MIN = 0.995     # [invented] the restoration's exterior against the cache's outer ring (the pass's own check was 0.25 m Hausdorff)
LON0, LAT0 = -104.9849, 39.7401


def main(argv):
    track, src = Path(argv[1]), Path(argv[2])
    cache_p = track / "source/buildings/drcog.cache.served.json"     # as served, like the restoration: one frame
    cache = json.loads(cache_p.read_text())
    by = {r["key"]: r for r in cache}
    building = {t["key"]: t["building_id"] for t in json.loads((track / "source/buildings/drcog.table.json").read_text())}
    m_lon, m_lat = _meters_per_degree(LAT0)
    xy = lambda p: ((p[0] - LON0) * m_lon, (p[1] - LAT0) * m_lat)
    raw = src.read_bytes()
    feats = json.loads(raw)["features"]
    bad, n_holes, area, worst = [], 0, 0.0, 1.0
    todo = {}
    for f in feats:
        k = f"drcog{f['properties']['OBJECTID']}"
        g = f["geometry"]
        if g["type"] != "Polygon" or len(g["coordinates"]) < 2:
            bad.append(f"{k}: not a Polygon with holes")
            continue
        if k not in by:
            bad.append(f"{k}: not a cache row")
            continue
        if building.get(k) != f["properties"]["Building_ID"]:
            bad.append(f"{k}: Building_ID {f['properties']['Building_ID']} is not the table's {building.get(k)}")
            continue
        ext = Polygon([xy(p) for p in g["coordinates"][0]]).buffer(0)
        mine = Polygon([xy(p) for p in by[k]["geom"]]).buffer(0)
        iou = ext.intersection(mine).area / ext.union(mine).area
        worst = min(worst, iou)
        if iou < OUTER_IOU_MIN:
            bad.append(f"{k}: the restoration's exterior is not the cache's outer ring (IoU {iou:.4f})")
            continue
        holes = []
        for ring in g["coordinates"][1:]:
            pts = [[round(p[0], 7), round(p[1], 7)] for p in ring]
            if pts[0] == pts[-1]:
                pts = pts[:-1]
            h = Polygon([xy(p) for p in pts]).buffer(0)
            if h.area <= 0 or h.difference(mine.buffer(0.05)).area > 0.01:
                bad.append(f"{k}: a hole does not lie inside its outer ring")
                continue
            holes.append(pts)
            area += h.area
        if len(holes) != f["properties"].get("source_holes", len(holes)):
            bad.append(f"{k}: {len(holes)} holes read, the restoration says {f['properties'].get('source_holes')}")
        todo[k] = holes
        n_holes += len(holes)
    if bad:
        raise SystemExit("carry_holes: refused, nothing written:\n  " + "\n  ".join(bad))
    for r in cache:
        r.pop("holes", None)
        if r["key"] in todo:
            r["holes"] = todo[r["key"]]
    cache_p.write_text(json.dumps(cache, indent=0))        # the 11-25 pass's own serialisation: only the new keys show in a diff
    prov = {
        "_what": "Where the \"holes\" in drcog.cache.served.json came from (register_drcog.py takes them to the track frame "
                 "in drcog.cache.json with the outer rings). They are not this folder's measurement.",
        "source": "DRCOG Building Roofprints 2024 (CC BY 3.0), the polygons' inner rings",
        "restored_by": "PLAYBOX Codex, on the PC, 2026-12-03: bridge request 70, receipt continuity 2434. It fetched the 2,218 source "
                       "polygons from DRCOG's feature service by OBJECTID with their ring hierarchies.",
        "file": "source-hole-geometries.geojson",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "rows_with_holes": len(todo), "holes": n_holes, "void_area_m2": round(area, 1),
        "checked_here": f"each OBJECTID is a cache row of the same Building_ID; each exterior is the cache's outer ring "
                        f"(least IoU {worst:.4f}, floor {OUTER_IOU_MIN}); each hole lies inside it",
        "not_carried": "4 source polygons with holes are not cache rows (held polygons have no row): the restoration's "
                       "hole-ledger.csv lists all 156 with 213 holes",
    }
    (track / "source/buildings/drcog.holes.provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    print(f"carry_holes: {n_holes} hole(s) into {len(todo)} cache row(s), {area:.0f} m2 of void; least exterior IoU {worst:.4f}; "
          f"source sha256 {prov['sha256'][:16]}...")


if __name__ == "__main__":
    main(sys.argv)
