"""Are the roofprints registered to the lidar? The translation of each footprint that best matches the lidar's own roof edge.

    python -I footprint_registration.py <tile.laz> <buildings.json> roof_forms.compare.json roof_forms.fronting.json <out.json>
            [--shift <east m> <north m>]

laspy + lazrs + pyproj + numpy (the lidar venv). <tile.laz> is ept_nodes_to_tile.py's (EPSG:32613, metres).

Why. The roofprints were taken from DRCOG's map service as WGS 84 lon / lat; the lidar's public nodes are in EPSG:3857.
Both are read here as the same datum (PROJ's EPSG:4326 -> EPSG:32613 and EPSG:3857 -> EPSG:32613 are plain projections).
If the service applied a real NAD83(2011) -> WGS 84 shift and the lidar's coordinates are NAD83(2011) relabelled, the
footprints sit about a metre off the roofs (PLAYBOX Codex measured -0.869 m east, +0.713 m north on DRCOG's 2024 data
against its native EPSG:6428). This measures it on the data itself.

Per building (a roofprint both measurements read flat, with enough roof points, standing well over its surroundings):
the lidar returns within BAND_M of its outline are split into HIGH (a roof: at least HIGH_SHARE of the roof's median
height over its ground) and LOW (at most LOW_SHARE of it). For a trial translation of the footprint, a HIGH point inside
it and a LOW point outside it AGREE with it. The best translation is the one most points agree with (a COARSE_M grid over
+/- REACH_M, then FINE_M round the best). A building is used only where the outline has contrast: at least EDGE_MIN of the
band's points are LOW (a party wall to a neighbour of the same height says nothing).

--shift applies a translation to every footprint first (metres east, north): the residual should then be near zero.
Every constant is [invented]; every number in the output is a count or a statistic of the points.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import lidar_building_heights as lh  # noqa: E402

BAND_M = 6.0        # [invented] returns this near the outline are read (more than the reach, so a trial never runs out of points)
REACH_M = 3.0       # [invented] trial translations out to this, each way
COARSE_M = 0.25
FINE_M = 0.05
FINE_REACH_M = 0.35
HIGH_SHARE = 0.6    # [invented]
LOW_SHARE = 0.35    # [invented]
N_ROOF_MIN = 300    # [invented] the fitted table's roof points
H_MIN_M = 6.0       # [invented] a roof lower than this has no clear edge against cars and awnings
EDGE_MIN = 0.25     # [invented] the share of the band's judged points that are LOW
PTS_MIN = 400       # [invented] judged points in the band
MAX_BUILDINGS = 80


def main(argv) -> int:
    import laspy
    from pyproj import CRS, Transformer
    shift = (0.0, 0.0)
    if "--shift" in argv:
        i = argv.index("--shift")
        shift = (float(argv[i + 1]), float(argv[i + 2]))
        del argv[i:i + 3]
    tile, bfile, cmp_p, fit_p, outp = (Path(a) for a in argv[:5])
    rows = {r["key"]: r for r in json.loads(bfile.read_text(encoding="utf-8"))}
    verdicts = {r["key"]: r for r in json.loads(cmp_p.read_text(encoding="utf-8"))["polygons"]}
    fits = json.loads(fit_p.read_text(encoding="utf-8"))["buildings"]
    with laspy.open(tile) as f:
        crs = f.header.parse_crs()
        las = f.read()
    to_m = Transformer.from_crs(CRS.from_epsg(4326), crs, always_xy=True)
    cls = np.asarray(las.classification, dtype=np.uint8)
    keep = (cls != 7) & (cls != 18)
    cloud = lh.Cloud(np.asarray(las.x)[keep], np.asarray(las.y)[keep], np.asarray(las.z)[keep], cls[keep],
                     np.asarray(las.return_number, dtype=np.uint8)[keep], np.asarray(las.number_of_returns, dtype=np.uint8)[keep])
    del las
    cand = [k for k, v in verdicts.items() if v.get("verdict") == "flat: confirmed by both" and k in fits and k in rows
            and (fits[k].get("n_roof") or 0) >= N_ROOF_MIN and (fits[k].get("median_m") or 0) >= H_MIN_M]
    coarse = np.arange(-REACH_M, REACH_M + 1e-9, COARSE_M)
    pooled = np.zeros((len(coarse), len(coarse)))
    out = []
    for k in cand:
        ring = [to_m.transform(p[0], p[1]) for p in rows[k]["footprint_lonlat"]]
        if ring[0] == ring[-1]:
            ring = ring[:-1]
        ring = [(x + shift[0], y + shift[1]) for x, y in ring]
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        idx = cloud.box(min(xs) - BAND_M, min(ys) - BAND_M, max(xs) + BAND_M, max(ys) + BAND_M)
        x, y, z, c, rn = cloud.x[idx], cloud.y[idx], cloud.z[idx], cloud.cls[idx], cloud.rn[idx]
        near = (lh.dist_to_ring(ring, x, y) <= BAND_M) & (rn == 1)
        x, y, z, c = x[near], y[near], z[near], c[near]
        g, h = fits[k]["ground_m"], fits[k]["median_m"]
        high = (c != 2) & (z - g >= HIGH_SHARE * h) & (z - g <= 1.5 * h + 3.0)
        low = (z - g <= LOW_SHARE * h)
        sel = high | low
        x, y, high = x[sel], y[sel], high[sel]
        n = len(x)
        if n < PTS_MIN or (~high).sum() < EDGE_MIN * n or high.sum() < 0.2 * n:
            continue

        def agree(dx, dy):
            inside = lh.point_in_ring(ring, x - dx, y - dy)
            return int((inside == high).sum())
        grid = np.array([[agree(dx, dy) for dx in coarse] for dy in coarse])          # [north index, east index]
        j, i = np.unravel_index(int(grid.argmax()), grid.shape)
        fine_e = np.arange(coarse[i] - FINE_REACH_M, coarse[i] + FINE_REACH_M + 1e-9, FINE_M)
        fine_n = np.arange(coarse[j] - FINE_REACH_M, coarse[j] + FINE_REACH_M + 1e-9, FINE_M)
        fgrid = np.array([[agree(dx, dy) for dx in fine_e] for dy in fine_n])
        best = fgrid.max()
        js, is_ = np.nonzero(fgrid >= best - 0)                                         # the plateau's centre, not its corner
        be, bn = float(fine_e[is_].mean()), float(fine_n[js].mean())
        a0 = agree(0.0, 0.0)
        out.append({"key": k, "n": n, "low_share": round(float((~high).mean()), 3), "h_m": h, "best_east_m": round(be, 3),
                    "best_north_m": round(bn, 3), "agree_at_zero": round(a0 / n, 4), "agree_at_best": round(float(best) / n, 4),
                    "gain_points": int(best - a0), "at_edge_of_reach": bool(abs(be) > REACH_M - 0.3 or abs(bn) > REACH_M - 0.3)})
        pooled += grid / n
        if len(out) >= MAX_BUILDINGS:
            break
    used = [r for r in out if not r["at_edge_of_reach"] and r["gain_points"] >= 0]
    E = np.array([r["best_east_m"] for r in used])
    N = np.array([r["best_north_m"] for r in used])
    W = np.array([max(1, r["gain_points"]) for r in used], dtype=float)
    stat = lambda a: {"median": round(float(np.median(a)), 3), "p25": round(float(np.percentile(a, 25)), 3),
                      "p75": round(float(np.percentile(a, 75)), 3), "mean": round(float(a.mean()), 3), "sd": round(float(a.std()), 3)}
    j, i = np.unravel_index(int(pooled.argmax()), pooled.shape)
    doc = {"_doc": "footprint_registration.py: per building, the footprint translation (metres east, north) most lidar returns "
                   "near its outline agree with; overall, their statistics and the pooled best on the coarse grid.",
           "shift_applied_first_m": {"east": shift[0], "north": shift[1]},
           "params": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
           "tile_crs": crs.to_epsg(), "candidates": len(cand), "judged": len(out), "used": len(used),
           "east_m": stat(E) if len(E) else None, "north_m": stat(N) if len(N) else None,
           "weighted_by_gain_m": {"east": round(float((E * W).sum() / W.sum()), 3), "north": round(float((N * W).sum() / W.sum()), 3)} if len(E) else None,
           "pooled_best_coarse_m": {"east": float(coarse[i]), "north": float(coarse[j])},
           "pooled_mean_agreement": {"at_zero": round(float(pooled[len(coarse) // 2, len(coarse) // 2] / max(1, len(out))), 4),
                                     "at_best": round(float(pooled.max() / max(1, len(out))), 4)},
           "buildings": out}
    outp.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"[registration] shift applied first {shift}; {len(cand)} candidates, {len(out)} judged, {len(used)} used; "
          f"best translation east {doc['east_m']}, north {doc['north_m']}; weighted {doc['weighted_by_gain_m']}; "
          f"pooled best {doc['pooled_best_coarse_m']}; mean agreement {doc['pooled_mean_agreement']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 6:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
