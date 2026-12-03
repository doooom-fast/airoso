"""Denver GP buildings against the road as it is drawn now: every planned roof-level polygon's least distance to the
carriageway edge, on one or more versions of the lap.

    python tracks/denver-grand-prix/source/buildings/check_against_road.py <track-dir> <out.json> \
        <label>=<centerline.local.json>[,<connectors.local.json>] [<label>=...]

The road here is the built ribbon: the centre line of data/centerline.local.json (points_xyz_m = east, up, north in
the track frame) widened by half of widths_m each side, and each side street's stub of data/connectors.local.json the
same way (those widths are [invented] by class, mouth_stubs.py says so). A raised median lies inside the ribbon, so a
footprint on a median is a footprint on the road here. Footprints are source/bespoke/buildings.json (planned) and
source/buildings/drcog.held.json's keys looked up in drcog.table.json are NOT geometry: held polygons have none in the
cache and are not judged.

HOLES (2026-12-03). A planned footprint is an outer ring; where source/buildings/drcog.cache.json carries the source's
"holes" for that key (a tower's cutout in its podium, a courtyard, a light well) the polygon judged here has them cut
out, so road inside a courtyard is not road under a roof. The report lists the polygons with holes and says whether the
lap or a stub reaches into any hole. A hole changes no distance to a polygon's OUTSIDE.

FRAME (2026-12-03). The footprints and holes read here are DRCOG's native rings in the track frame
(native_roofprints.py), the frame the road is in. The first two runs of this check read the rings as the map service
serves them, 1.12 m off the road: their sub-metre distances were wrong by up to that much (the README has both tables).

Per polygon and version: `lap_m`, the least distance from its outline to the lap ribbon's edge (negative = inside the
ribbon by that much), `stub_m` the same for the nearest side-street stub. Reported: every polygon with either under
TOUCH_M, and every polygon whose `lap_m` differs by more than MOVED_M between two versions (only where either is under
NEAR_M: far blocks do not care which kerb moved).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.geometry.projection import _meters_per_degree  # noqa: E402  (the track's own lon/lat -> metres)

# Footprints go to the track frame the way the build puts them there: the origin of the centre line file and
# scripts.geometry.projection's series (what tools/author_bespoke_blend.py stands a footprint with). The 11-25 pass's own
# scripts used a two-term series instead, which is 0.87 m short in east at the lap's west end (1,637 m from the origin)
# and 0.15 m at its east end; its lap_distance_m and on_road_m2 carry that. The footprints are lon/lat and do not.
TOUCH_M = 0.0     # at or under this: the outline touches or overlaps the road
NEAR_M = 150.0    # [invented] the MOVED list looks only this near
MOVED_M = 0.5     # the brief's: a change of more than this between two versions is listed


def ribbon(points, widths):
    """the ribbon's polygon: one quad per segment, unioned (a closed lap's last point repeats its first)"""
    quads = []
    for (a, wa), (b, wb) in zip(zip(points, widths), zip(points[1:], widths[1:])):
        dx, dz = b[0] - a[0], b[2] - a[2]
        n = math.hypot(dx, dz)
        if n < 1e-6:
            continue
        nx, nz = -dz / n, dx / n
        q = Polygon([(a[0] + nx * wa / 2, a[2] + nz * wa / 2), (b[0] + nx * wb / 2, b[2] + nz * wb / 2),
                     (b[0] - nx * wb / 2, b[2] - nz * wb / 2), (a[0] - nx * wa / 2, a[2] - nz * wa / 2)])
        if q.is_valid and q.area > 0:
            quads.append(q)
    # the joints between quads: a disc of the half width at each vertex closes the outside of a bend
    discs = [LineString([(p[0], p[2]), (p[0] + 1e-6, p[2])]).buffer(w / 2, quad_segs=8) for p, w in zip(points, widths)]
    return unary_union(quads + discs)


def signed(poly, road):
    """least distance from the polygon to the road area; negative when they overlap (by the deepest reach of the
    polygon's outline into the road)"""
    if not poly.intersects(road):
        return round(poly.distance(road), 2)
    inside = poly.intersection(road)
    edge = road.boundary
    deep = max((edge.distance(g.representative_point()) for g in getattr(inside, "geoms", [inside])), default=0.0)
    return -round(max(deep, 0.01), 2)


def main(argv):
    track, out = Path(argv[1]), Path(argv[2])
    rows = json.loads((track / "source/bespoke/buildings.json").read_text())
    holes = {r["key"]: r["holes"] for r in json.loads((track / "source/buildings/drcog.cache.json").read_text()) if r.get("holes")}
    polys, voids, origin = {}, {}, None
    versions = {}
    for arg in argv[3:]:
        label, files = arg.split("=", 1)
        cl, _, con = files.partition(",")
        c = json.loads(Path(cl).read_text())
        o = (c["origin"]["lon"], c["origin"]["lat"])
        if origin is None:
            origin = o
            m_lon, m_lat = _meters_per_degree(o[1])
            to_xy = lambda q: ((q[0] - o[0]) * m_lon, (q[1] - o[1]) * m_lat)
            for r in rows:
                p = Polygon([to_xy(q) for q in r["footprint_lonlat"]], [[to_xy(q) for q in h] for h in holes.get(r["key"], [])])
                polys[r["key"]] = p if p.is_valid else p.buffer(0)
                if r["key"] in holes:
                    voids[r["key"]] = unary_union([Polygon([to_xy(q) for q in h]).buffer(0) for h in holes[r["key"]]])
        elif o != origin:
            raise SystemExit(f"{label}: its origin {o} is not the first version's {origin}")
        lap = ribbon(c["points_xyz_m"], c["widths_m"])
        stubs = None
        if con:
            stubs = unary_union([ribbon(k["points_xyz_m"], k["widths_m"])
                                 for k in json.loads(Path(con).read_text())["connectors"]])
        res = {}
        for key, p in polys.items():
            res[key] = {"lap_m": signed(p, lap), "stub_m": signed(p, stubs) if stubs is not None else None}
        road = lap if stubs is None else unary_union([lap, stubs])
        in_hole = sorted(k for k, v in voids.items() if v.intersects(road))
        versions[label] = {"points": len(c["points_xyz_m"]), "polygons": res, "road_in_a_hole": in_hole}
    labels = list(versions)
    report = {"_what": __doc__.split("\n\n")[0], "touch_m": TOUCH_M, "moved_m": MOVED_M, "near_m": NEAR_M,
              "origin_lon_lat": list(origin), "projection": "scripts.geometry.projection._meters_per_degree",
              "polygons": len(polys), "polygons_with_holes": len(voids),
              "holes": sum(len(h) for k, h in holes.items() if k in polys), "versions": {}}
    for lb in labels:
        res = versions[lb]["polygons"]
        on_lap = sorted(((k, v["lap_m"]) for k, v in res.items() if v["lap_m"] <= TOUCH_M), key=lambda t: t[1])
        on_stub = sorted(((k, v["stub_m"]) for k, v in res.items()
                          if v["stub_m"] is not None and v["stub_m"] <= TOUCH_M and v["lap_m"] > TOUCH_M), key=lambda t: t[1])
        near = [v["lap_m"] for v in res.values()]
        report["versions"][lb] = {
            "lap_points": versions[lb]["points"],
            "on_the_lap_ribbon": [{"key": k, "lap_m": d} for k, d in on_lap],
            "on_a_side_street_stub_only": [{"key": k, "stub_m": d} for k, d in on_stub],
            "road_reaches_into_a_hole_of": versions[lb]["road_in_a_hole"],
            "within_3_m_of_the_lap": sum(1 for d in near if 0 < d <= 3.0),
            "within_60_m_of_the_lap": sum(1 for d in near if d <= 60.0),
        }
    if len(labels) >= 2:
        a, b = labels[0], labels[1]
        moved = []
        for k in polys:
            da, db = versions[a]["polygons"][k]["lap_m"], versions[b]["polygons"][k]["lap_m"]
            if min(da, db) <= NEAR_M and abs(da - db) > MOVED_M:
                moved.append({"key": k, a: da, b: db, "change_m": round(db - da, 2)})
        report["moved_between"] = {"from": a, "to": b, "rows": sorted(moved, key=lambda r: -abs(r["change_m"]))}
    out.write_text(json.dumps(report, indent=1) + "\n")
    for lb in labels:
        v = report["versions"][lb]
        print(f"[{lb}] {report['polygons_with_holes']} of {report['polygons']} polygons have holes ({report['holes']}); the road "
              f"reaches into a hole of {len(v['road_reaches_into_a_hole_of'])}")
        print(f"[{lb}] {v['lap_points']} lap points: {len(v['on_the_lap_ribbon'])} polygon(s) on the lap ribbon, "
              f"{len(v['on_a_side_street_stub_only'])} on a side-street stub only, {v['within_3_m_of_the_lap']} within 3 m, "
              f"{v['within_60_m_of_the_lap']} within 60 m")
    if len(labels) >= 2:
        print(f"moved by more than {MOVED_M} m between {labels[0]} and {labels[1]}: {len(report['moved_between']['rows'])}")


if __name__ == "__main__":
    main(sys.argv)
