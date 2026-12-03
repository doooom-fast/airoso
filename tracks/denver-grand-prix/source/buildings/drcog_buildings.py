"""Denver GP downtown buildings, pass 1: the DRCOG 2024 roofprints (3D stereo-compiled, a polygon per roof level) checked against
the 2020 USGS lidar and Drive 1's built road, written as the buildings-cache schema tools/plan_buildings.py reads
(plan_denver.py runs it).

    python -I tracks/denver-grand-prix/source/buildings/drcog_buildings.py --roofprints <BUILDING_ROOFPRINTS.geojson>
        --lidar <dir of .laz> --road <denver-atlas-fit.npz> --lap <gate_centerline.json> --out <this dir>

Per roofprint polygon (a roof LEVEL; tiers of one building share Building_ID and do not overlap: a podium carries a hole where
its tower stands):
  height   DRCOG Bldg_Height (ft, "for pitched roofs the highest point") x 0.3048, over the building's common lowest ground.
           MEASURED (photogrammetric, 2024 aerial). It is the height that stands.
  check    the 2020 lidar's single non-ground returns inside the polygon less its holes, INSET_M from its walls; ground = the
           class-2 median in a ring 1-15 m outside, outside every roofprint. p50 and p95 over that ground, against DRCOG.
           verdicts: agree / lidar_low / lidar_high / uncovered (fewer than ROOF_MIN roof points: the tiles are corridor
           nodes near the lap, not full coverage).
  road     share of the polygon (less holes) over Drive 1's built road triangles (the furniture-boundary audit's triangles).
           Over ROAD_HOLD_M2: held (the author would refuse it on the road; the convention centre roof over Stout is one).
  held     the Capitol (334163) and McNichols (334350), authored separately; Foundation/Ruin; on the built road.
  era      no roof in the May 2020 lidar (bare-ground returns inside the walls) where 2024 has one: built 2020-24. It STANDS
           (the newest city) and is flagged post_2020, so the 2020-vs-today call (PLAN D8) stays Kevin's.
Thresholds below are [invented] unless said.

FRAME (found 2026-12-03, not fixed here). <BUILDING_ROOFPRINTS.geojson> is the map service's WGS 84 placement, which stands
0.866 m west and 0.713 m north of the track frame the lidar and the road are in (README, "The frame"). This pass read the
lidar and the road against the rings as served, so the lidar readings, lap_distance_m, on_road_m2 and the held test in
drcog.table.json were made 1.12 m off; they are not re-run. The cache this script writes is the as-served one
(drcog.cache.served.json); the plan's cache, drcog.cache.json, is written by native_roofprints.py from native rings.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import laspy
import numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree

FT = 0.3048
LON0, LAT0 = -104.9849, 39.7401                       # the track's ENU origin (centerline.local.json)
MLAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
MLON = 111412.84 * math.cos(math.radians(LAT0))
AUTHORED = {334163: "the Colorado State Capitol, authored separately (Codex 3a42f7c3, in the Drive 2 Preview)",
            334350: "the McNichols Building, authored separately (Civic r2, in the Drive 2 Preview)"}
INSET_M = 0.75            # [invented] (tools/lidar_building_heights.py's): roof points this far inside the walls
RING_M = (1.0, 15.0)      # [invented] ground ring outside the walls
ROOF_MIN = 12             # [invented] fewer roof points than this: uncovered (corridor tiles are sparse: ~2-6 pts/m2)
GROUND_MIN = 8            # [invented]
AGREE_M, AGREE_SHARE = 2.5, 0.12   # [invented] |lidar p95 - DRCOG| within max(2.5 m, 12 %): agree
NO_ROOF_M = 1.5           # [invented] lidar p50 under this over the ground: no roof stood there in 2020
ABSENT_GROUND_SHARE = 0.3  # [invented] this share of the inset returns on bare ground ...
ABSENT_HEIGHT_SHARE = 0.5  # [invented] ... and the roof under half DRCOG's: the building was not standing in May 2020
ROAD_HOLD_M2 = 2.0       # [invented] more than this of the polygon over built road: held
TYPE_TAG = {"Commercial": "commercial", "Public": "civic", "Parking Structure": "parking", "Garage/Shed": "garage",
            "Tank": "storage_tank", "Misc": "yes"}


def en(lon, lat):
    return (np.asarray(lon) - LON0) * MLON, (np.asarray(lat) - LAT0) * MLAT


def inside(ring, x, y):
    """even-odd test of points (x, y arrays) in a ring (N x 2)"""
    res = np.zeros(len(x), bool)
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        hit = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / np.where(yj - yi == 0, 1e-12, yj - yi) + xi)
        res ^= hit
        j = i
    return res


def in_poly(outer, holes, x, y):
    r = inside(outer, x, y)
    for h in holes:
        r &= ~inside(h, x, y)
    return r


def edge_dist(rings, x, y):
    pts = []
    for r in rings:
        for a, b in zip(r, np.roll(r, -1, axis=0)):
            k = max(1, int(np.hypot(*(b - a)) / 0.25))
            pts.append(a + (b - a) * (np.arange(k)[:, None] / k))
    return cKDTree(np.vstack(pts)).query(np.c_[x, y])[0]


def area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--roofprints", required=True)
    ap.add_argument("--lidar", required=True)
    ap.add_argument("--road", required=True)
    ap.add_argument("--lap", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    g = json.loads(Path(a.roofprints).read_text())
    to3857 = Transformer.from_crs(4326, 3857, always_xy=True)

    # lidar, in the track's ENU (lon/lat through pyproj, then the track's own lon/lat -> metres)
    xs, ys, zs, cl, single = [], [], [], [], []
    tiles = sorted(glob.glob(str(Path(a.lidar) / "*.laz")))
    to_ll = Transformer.from_crs(3857, 4326, always_xy=True)
    for f in tiles:
        las = laspy.read(f)
        lon, lat = to_ll.transform(np.asarray(las.x), np.asarray(las.y))
        e, n = en(lon, lat)
        xs.append(e); ys.append(n); zs.append(np.asarray(las.z)); cl.append(np.asarray(las.classification))
        single.append(np.asarray(las.number_of_returns) == 1)
    X, Y, Z, C, S = (np.concatenate(v) for v in (xs, ys, zs, cl, single))
    keep = ~np.isin(C, (7, 18, 20))
    X, Y, Z, C, S = X[keep], Y[keep], Z[keep], C[keep], S[keep]
    tree = cKDTree(np.c_[X, Y])
    print(f"[drcog] lidar {len(X):,} points from {len(tiles)} tiles")

    # road triangles (E, N): the furniture-boundary audit's
    tri = np.load(a.road)["world_triangles"][:, :, :2]
    tc = tri.mean(axis=1)
    ttree = cKDTree(tc)
    trad = np.max(np.linalg.norm(tri - tc[:, None, :], axis=2), axis=1)
    rmax = float(trad.max())

    def on_road(px, py):
        hit = np.zeros(len(px), bool)
        for k, idx in enumerate(ttree.query_ball_point(np.c_[px, py], rmax)):
            for t in idx:
                p0, p1, p2 = tri[t]
                v0, v1, v2 = p2 - p0, p1 - p0, np.array([px[k], py[k]]) - p0
                d00, d01, d02, d11, d12 = v0 @ v0, v0 @ v1, v0 @ v2, v1 @ v1, v1 @ v2
                den = d00 * d11 - d01 * d01
                if abs(den) < 1e-12:
                    continue
                u = (d11 * d02 - d01 * d12) / den
                v = (d00 * d12 - d01 * d02) / den
                if u >= 0 and v >= 0 and u + v <= 1:
                    hit[k] = True
                    break
        return hit

    # lap distance
    lap = np.array(json.loads(Path(a.lap).read_text())["points_xyz_m"])
    L = np.c_[lap[:, 0], lap[:, 2]]
    dense = np.vstack([L[i] + (L[i + 1] - L[i]) * (np.arange(max(1, int(np.hypot(*(L[i + 1] - L[i])))))[:, None]
                                                    / max(1, int(np.hypot(*(L[i + 1] - L[i])))))
                       for i in range(len(L) - 1)])
    laptree = cKDTree(dense)

    polys = []
    for f in g["features"]:
        p = f["properties"]
        rings = f["geometry"]["coordinates"]
        enr = []
        for r in rings:
            r = np.asarray(r)[:, :2]
            e, n = en(r[:, 0], r[:, 1])
            enr.append(np.c_[e, n][:-1] if np.allclose(r[0], r[-1]) else np.c_[e, n])
        polys.append({"p": p, "ll": [np.asarray(r)[:, :2] for r in rings], "outer": enr[0], "holes": enr[1:]})
    # every roofprint's cells, for the ground ring's exclusion
    allrings = [q["outer"] for q in polys]
    # COURTYARDS: a hole no other roofprint fills (its centre inside no other polygon's outer ring). The cache schema keeps
    # outer rings only, so the planner roofs it over at the polygon's height: counted here, per polygon
    centres = defaultdict(list)
    for i, q in enumerate(polys):
        c = q["outer"].mean(axis=0)
        centres[(int(c[0] // 50), int(c[1] // 50))].append(i)
    for i, q in enumerate(polys):
        open_m2 = 0.0
        for h in q["holes"]:
            hc = h.mean(axis=0)
            filled = False
            for gx in (-2, -1, 0, 1, 2):
                for gy in (-2, -1, 0, 1, 2):
                    for j in centres.get((int(hc[0] // 50) + gx, int(hc[1] // 50) + gy), ()):
                        if j != i and inside(polys[j]["outer"], np.array([hc[0]]), np.array([hc[1]]))[0]:
                            filled = True
                            break
                    if filled:
                        break
                if filled:
                    break
            if not filled:
                open_m2 += area(h)
        q["courtyard_m2"] = round(open_m2, 1)

    rows, table, held = [], [], []
    tally = Counter()
    for q in polys:
        p, outer, holes = q["p"], q["outer"], q["holes"]
        bid, oid = int(p["Building_ID"]), int(p["OBJECTID"])
        key = f"drcog{oid}"
        h_m = round((p["Bldg_Height"] or 0) * FT, 2)
        a_m2 = area(outer) - sum(area(h) for h in holes)
        lapd = float(laptree.query(outer)[0].min())
        rec = {"key": key, "object_id": oid, "building_id": bid, "type": p["Bldg_Type"], "update_status": p["Update_Status"],
               "area_m2": round(a_m2, 1), "drcog_height_m": h_m, "ground_ft": p["Ground_Elevation"],
               "lap_distance_m": round(lapd, 1), "courtyard_roofed_over_m2": q["courtyard_m2"]}
        # grid samples inside the polygon (1 m, at least 30)
        x0, y0 = outer.min(axis=0)
        x1, y1 = outer.max(axis=0)
        step = max(0.5, min(1.0, math.sqrt(max(a_m2, 1) / 30)))
        gx, gy = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
        gx, gy = gx.ravel(), gy.ravel()
        m = in_poly(outer, holes, gx, gy)
        gx, gy = gx[m], gy[m]
        road_m2 = float(on_road(gx, gy).sum() * step * step) if len(gx) and lapd < 40 else 0.0
        rec["on_road_m2"] = round(road_m2, 1)
        # lidar
        cand = tree.query_ball_point([(x0 + x1) / 2, (y0 + y1) / 2], math.hypot(x1 - x0, y1 - y0) / 2 + RING_M[1])
        cand = np.asarray(cand, int)
        verdict, lid = "uncovered", {}
        if len(cand):
            cx, cy, cz, cc, cs = X[cand], Y[cand], Z[cand], C[cand], S[cand]
            ins = in_poly(outer, holes, cx, cy)
            d = edge_dist([outer] + holes, cx, cy)
            roof = ins & (d >= INSET_M) & (cc != 2) & cs
            ring = (~inside(outer, cx, cy)) & (cc == 2) & (d >= RING_M[0]) & (d <= RING_M[1])
            if ring.any():
                for r2 in allrings:
                    if r2 is outer:
                        continue
                    if (r2[:, 0].max() < cx.min() or r2[:, 0].min() > cx.max() or r2[:, 1].max() < cy.min()
                            or r2[:, 1].min() > cy.max()):
                        continue
                    ring &= ~inside(r2, cx, cy)
            gz = cz[ring]
            inner = ins & (d >= INSET_M)
            gshare = float((cc[inner] == 2).mean()) if inner.any() else None
            lid_gshare = None if gshare is None else round(gshare, 2)
            if roof.sum() >= ROOF_MIN and len(gz) >= GROUND_MIN:
                ground = float(np.median(gz))
                rz = cz[roof] - ground
                p50, p95 = float(np.percentile(rz, 50)), float(np.percentile(rz, 95))
                lid = {"n_roof": int(roof.sum()), "n_ground": int(len(gz)), "ground_m": round(ground, 2),
                       "p50_m": round(p50, 2), "p95_m": round(p95, 2)}
                lid["ground_share_inside"] = lid_gshare
                tol = max(AGREE_M, AGREE_SHARE * h_m)
                if p50 < NO_ROOF_M or (lid_gshare is not None and lid_gshare > ABSENT_GROUND_SHARE
                                       and p95 < ABSENT_HEIGHT_SHARE * h_m):
                    verdict = "no_roof_2020"
                elif abs(p95 - h_m) <= tol:
                    verdict = "agree"
                elif p95 < h_m:
                    verdict = "lidar_low"
                else:
                    verdict = "lidar_high"
        rec["lidar_2020"] = lid
        rec["lidar_verdict"] = verdict
        tally[verdict] += 1
        why = None
        if bid in AUTHORED:
            why = AUTHORED[bid]
        elif p["Bldg_Type"] == "Foundation/Ruin":
            why = "Foundation/Ruin: no building stands"
        elif road_m2 > ROAD_HOLD_M2:
            why = f"{road_m2:.0f} m2 over Drive 1's built road (a roof over the road, or a footprint the road misses): hold"
        rec["held"] = why
        # ERA: no roof in the May 2020 lidar where 2024 has one (ground returns inside the walls): built 2020-24. It STANDS
        # (the 2024 city, the newest source) and is listed, so the 2020-vs-today call (PLAN D8) stays Kevin's
        rec["post_2020"] = verdict == "no_roof_2020" and h_m >= NO_ROOF_M * 2
        table.append(rec)
        if why:
            held.append({"key": key, "building_id": bid, "type": p["Bldg_Type"], "why": why, "lap_distance_m": round(lapd, 1)})
            continue
        if p["Bldg_Type"] == "Residential":
            tag = "house" if (a_m2 < 350 and h_m < 12) else "apartments"
        else:
            tag = TYPE_TAG.get(p["Bldg_Type"], "yes")
        src = (f"DRCOG 2024 roofprint {oid} (building {bid}, {p['Bldg_Type']}, {p['Update_Status']}): {p['Bldg_Height']} ft "
               f"stereo height over the common lowest ground; 2020 lidar {verdict}"
               + (f" (p95 {lid['p95_m']} m, n {lid['n_roof']})" if lid else "")
               + ("; POST-2020: not standing in the May 2020 lidar" if rec["post_2020"] else ""))
        rows.append({"key": key, "building": tag, "levels": None, "height": f"{h_m}",
                     "geom": [[round(float(x), 7), round(float(y), 7)] for x, y in q["ll"][0][:-1]], "_source": src})
    # AS SERVED (2026-12-03): register_drcog.py writes drcog.cache.json, in the track frame, from this file
    (out / "drcog.cache.served.json").write_text(json.dumps(rows, indent=0))
    (out / "drcog.table.json").write_text(json.dumps(table, indent=1))
    (out / "drcog.held.json").write_text(json.dumps(held, indent=1))
    print(f"[drcog] {len(polys)} roofprint polygons: {len(rows)} to plan, {len(held)} held; lidar {dict(tally)}; "
          f"post-2020 {sum(1 for r in table if r['post_2020'] and not r['held'])}")
    print("[drcog] held by reason:", Counter(h["why"].split(":")[0].split(",")[0] for h in held).most_common())


if __name__ == "__main__":
    main()
