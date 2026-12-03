"""Are the roofprints registered to the aerial? The translation of each footprint that puts its outline on the photo's edges.

    python -I aerial_registration.py <dir of DRAPP 2022 tiles (.tif + .tfw)> <buildings.json> <lidar registration.json> <out.json>

numpy + Pillow + pyproj. The third leg of the registration check beside footprint_registration.py (footprint against the
lidar's roof edge): the same footprints against the DRAPP 2022 orthophoto (DRCOG, 3 inch, EPSG:6428 US survey feet), read
in the photo's own coordinates. A footprint's lon / lat go to EPSG:6428 with PROJ's EPSG:4326 -> EPSG:6428, which is a
zero datum shift (the track's frame is NAD83(2011) lon / lat written as WGS 84): the path source/widths/widths.py reads
the tiles by.

Per building: the photo round the footprint, as brightness; its gradient magnitude; the mean gradient along the footprint's
outline (a point every STEP_M) for every trial translation on a GRID_M grid out to REACH_M. The best translation is where
the outline lies on the strongest edges. A building counts only where that peak stands PEAK_MIN times over the median trial
(a roof the same tone as its surroundings has no edge to find).

RELIEF. An orthophoto rectified to the ground shows a roof edge displaced away from the photo's nadir by the roof's height
times the tangent of the off-nadir angle, and the nadirs are not known here. So only LOW buildings are read (the caller
passes the lidar test's list, which this cuts at H_MAX_M), each result carries its height, and the displacement is left
in as scatter: across buildings spread over several exposures its direction varies, so it widens the spread rather than
moving the median. It is not removed, and the per-building numbers are not better than about a metre.
Every constant is [invented].
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

FT = 1200.0 / 3937.0     # the US survey foot
PX_FT = 0.25
TILE_PX = 10560
REACH_M = 3.0
GRID_M = 0.1
STEP_M = 0.25
PAD_M = 4.0
PEAK_MIN = 1.25
H_MAX_M = 10.0


def main(argv) -> int:
    from PIL import Image
    from pyproj import CRS, Transformer
    Image.MAX_IMAGE_PIXELS = None
    tiles_dir, bfile, lidar_p, outp = (Path(a) for a in argv[:4])
    rows = {r["key"]: r for r in json.loads(bfile.read_text(encoding="utf-8"))}
    lidar = {b["key"]: b for b in json.loads(lidar_p.read_text(encoding="utf-8"))["buildings"]}
    to_sp = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(6428), always_xy=True)
    tiles = {}
    for tfw in tiles_dir.glob("*.tfw"):
        a = [float(v) for v in tfw.read_text().split()]
        tiles[tfw.stem] = (a[4] - a[0] / 2, a[5] - a[3] / 2)          # the outer corner of the upper-left pixel (x, y), feet

    def crop(x0, y0, x1, y1):
        """brightness of the state-plane box (feet), north up, or None where a tile is missing"""
        w, h = int(round((x1 - x0) / PX_FT)), int(round((y1 - y0) / PX_FT))
        out = np.full((h, w), np.nan, dtype=np.float32)
        for name, (ux, uy) in tiles.items():
            c0, r0 = int(round((x0 - ux) / PX_FT)), int(round((uy - y1) / PX_FT))
            ic0, ir0, ic1, ir1 = max(0, c0), max(0, r0), min(TILE_PX, c0 + w), min(TILE_PX, r0 + h)
            if ic1 <= ic0 or ir1 <= ir0:
                continue
            part = np.asarray(Image.open(tiles_dir / (name + ".tif")).crop((ic0, ir0, ic1, ir1)).convert("RGB"), dtype=np.float32).mean(axis=2)
            out[ir0 - r0:ir1 - r0, ic0 - c0:ic1 - c0] = part
        return None if np.isnan(out).any() else out
    shifts = np.arange(-REACH_M, REACH_M + 1e-9, GRID_M)
    res = []
    for k, lb in lidar.items():
        if lb["h_m"] > H_MAX_M or lb.get("at_edge_of_reach") or k not in rows:
            continue
        ring = np.array([to_sp.transform(p[0], p[1]) for p in rows[k]["footprint_lonlat"]])
        if (ring[0] == ring[-1]).all():
            ring = ring[:-1]
        pad = (REACH_M + PAD_M) / FT
        x0, y0, x1, y1 = ring[:, 0].min() - pad, ring[:, 1].min() - pad, ring[:, 0].max() + pad, ring[:, 1].max() + pad
        img = crop(x0, y0, x1, y1)
        if img is None:
            continue
        k3 = np.ones(5, dtype=np.float32) / 5                            # a 5 px (38 cm) box blur, then the gradient
        sm = np.apply_along_axis(lambda v: np.convolve(v, k3, mode="same"), 0, np.apply_along_axis(lambda v: np.convolve(v, k3, mode="same"), 1, img))
        gy, gx = np.gradient(sm)
        mag = np.hypot(gx, gy)
        pts = []
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            n = max(1, int(np.hypot(*(b - a)) * FT / STEP_M))
            pts += [a + (b - a) * i / n for i in range(n)]
        pts = np.array(pts)
        score = np.zeros((len(shifts), len(shifts)))
        for j, dn in enumerate(shifts):
            for i, de in enumerate(shifts):
                c = np.round((pts[:, 0] + de / FT - x0) / PX_FT).astype(int)
                r = np.round((y1 - (pts[:, 1] + dn / FT)) / PX_FT).astype(int)
                score[j, i] = mag[r, c].mean()
        j, i = np.unravel_index(int(score.argmax()), score.shape)
        peak = float(score.max() / max(1e-6, np.median(score)))
        res.append({"key": k, "h_m": lb["h_m"], "aerial_east_m": round(float(shifts[i]), 2), "aerial_north_m": round(float(shifts[j]), 2),
                    "peak_over_median": round(peak, 2), "at_edge_of_reach": bool(abs(shifts[i]) > REACH_M - 0.3 or abs(shifts[j]) > REACH_M - 0.3),
                    "lidar_east_m": lb["best_east_m"], "lidar_north_m": lb["best_north_m"]})
    used = [r for r in res if r["peak_over_median"] >= PEAK_MIN and not r["at_edge_of_reach"]]

    def stat(a):
        a = np.asarray(a, dtype=float)
        return {"n": int(len(a)), "median": round(float(np.median(a)), 2), "p25": round(float(np.percentile(a, 25)), 2),
                "p75": round(float(np.percentile(a, 75)), 2), "mean": round(float(a.mean()), 2), "sd": round(float(a.std()), 2)} if len(a) else None
    doc = {"_doc": "aerial_registration.py. A vector is the translation (metres east, north) that moves the FIRST onto the SECOND. "
                   "footprint_to_aerial and footprint_to_lidar are measured per building; lidar_to_aerial is their difference.",
           "params": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float))},
           "read": len(res), "used": len(used),
           "footprint_to_aerial_m": {"east": stat([r["aerial_east_m"] for r in used]), "north": stat([r["aerial_north_m"] for r in used])},
           "footprint_to_lidar_m": {"east": stat([r["lidar_east_m"] for r in used]), "north": stat([r["lidar_north_m"] for r in used])},
           "lidar_to_aerial_m": {"east": stat([r["aerial_east_m"] - r["lidar_east_m"] for r in used]),
                                 "north": stat([r["aerial_north_m"] - r["lidar_north_m"] for r in used])},
           "buildings": res}
    outp.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"[aerial] {len(res)} read, {len(used)} used")
    for name in ("footprint_to_aerial_m", "footprint_to_lidar_m", "lidar_to_aerial_m"):
        print(f"   {name}: east {doc[name]['east']}, north {doc[name]['north']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
