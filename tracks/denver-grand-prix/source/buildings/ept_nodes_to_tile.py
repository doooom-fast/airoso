"""The lidar nodes of lidar_nodes.json as ONE tile in true metres, for tools/lidar_building_heights.py and
tools/lidar_roof_forms.py. laspy + lazrs + pyproj + numpy (the lidar venv), python -I: it reads downloaded data.

    python -I ept_nodes_to_tile.py lidar_nodes.json <dir of nodes> <buildings.json> <out.laz>

Why. The USGS public Entwine nodes are in EPSG:3857 (Web Mercator), where one unit on the ground at Denver's latitude is
about 0.77 m, and the two tools read every horizontal threshold (the 0.75 m inset, the ground ring, the 1 m cover cells)
in the tile's own units. Read as they are, every one of those would be about 23 % short. The low-depth nodes also span the
whole flight (about 130 x 158 km), which the tools' keep mask would have to cover. So: every listed node is read, the points
inside the footprints' lon/lat box plus PAD_M are kept, x / y are projected from EPSG:3857 to EPSG:32613 (WGS 84 / UTM zone
13N: metres, the same datum, so no datum shift enters; the grid scale at Denver is within 0.04 % of true), z is untouched
(NAVD88 metres), and classification, return number and number of returns are carried as they are. An Entwine tile set
holds each point in exactly one node, so the union of the nodes at every depth is the full-resolution cloud there.
Nothing is thinned, filtered or reclassified. The tile never enters the repo.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

PAD_M = 60.0     # round the footprints' box: more than the tools' widest ground ring (30 m) plus their keep margin


def main(argv) -> int:
    import laspy
    from pyproj import CRS, Transformer
    doc = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    ndir, rows, outp = Path(argv[1]), json.loads(Path(argv[2]).read_text(encoding="utf-8")), Path(argv[3])
    lons = [p[0] for r in rows for p in r["footprint_lonlat"]]
    lats = [p[1] for r in rows for p in r["footprint_lonlat"]]
    src, dst = CRS.from_epsg(3857), CRS.from_epsg(32613)
    ll_merc = Transformer.from_crs(CRS.from_epsg(4326), src, always_xy=True)
    merc_utm = Transformer.from_crs(src, dst, always_xy=True)
    k = 1.0 / np.cos(np.radians(float(np.mean(lats))))          # Mercator units per ground metre here
    x0, y0 = ll_merc.transform(min(lons), min(lats))
    x1, y1 = ll_merc.transform(max(lons), max(lats))
    x0, y0, x1, y1 = x0 - PAD_M * k, y0 - PAD_M * k, x1 + PAD_M * k, y1 + PAD_M * k
    xs, ys, zs, cs, rns, nrs = [], [], [], [], [], []
    read = 0
    for n in doc["nodes"]:
        with laspy.open(ndir / (n["node"] + ".laz")) as f:
            crs = f.header.parse_crs()
            if crs is None or crs.to_epsg() != 3857:
                raise SystemExit(f"{n['node']}: not EPSG:3857 ({crs.name if crs is not None else None})")
            las = f.read()
        read += len(las.x)
        x, y = np.asarray(las.x), np.asarray(las.y)
        keep = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
        ux, uy = merc_utm.transform(x[keep], y[keep])
        xs.append(np.asarray(ux)); ys.append(np.asarray(uy)); zs.append(np.asarray(las.z)[keep])
        cs.append(np.asarray(las.classification, dtype=np.uint8)[keep])
        rns.append(np.asarray(las.return_number, dtype=np.uint8)[keep])
        nrs.append(np.asarray(las.number_of_returns, dtype=np.uint8)[keep])
    x, y, z = np.concatenate(xs), np.concatenate(ys), np.concatenate(zs)
    hdr = laspy.LasHeader(point_format=1, version="1.2")
    hdr.scales = np.array([0.001, 0.001, 0.001])
    hdr.offsets = np.array([np.floor(x.min()), np.floor(y.min()), 0.0])
    hdr.add_crs(dst)
    out = laspy.LasData(hdr)
    out.x, out.y, out.z = x, y, z
    out.classification = np.concatenate(cs)
    out.return_number = np.concatenate(rns)
    out.number_of_returns = np.concatenate(nrs)
    out.write(str(outp))
    cls, cnt = np.unique(np.concatenate(cs), return_counts=True)
    print(f"[tile] {len(doc['nodes'])} nodes, {read:,} points read, {len(x):,} kept in the footprints' box + {PAD_M:g} m; "
          f"classes {dict(zip(cls.tolist(), cnt.tolist()))}; EPSG:32613, "
          f"x {x.min():.1f}..{x.max():.1f}, y {y.min():.1f}..{y.max():.1f}, z {z.min():.1f}..{z.max():.1f} -> {outp}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
