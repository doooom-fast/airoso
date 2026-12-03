"""A copy of a buildings file with every footprint translated (metres east, north). Standard library only.

    python shift_footprints.py <buildings.json> <east m> <north m> <out.json>

For the DECLARED registration correction of lidar_roof_job.md: the roofprints came from DRCOG's map service as WGS 84
lon / lat and sit about a metre north-west of the lidar's roofs (footprint_registration.py measures it). The lidar tools
are run on this shifted copy; nothing in the tools is changed, and the plan's own footprints are NOT changed by this.
Metres are turned to degrees with the repo's own series at each point's latitude.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def meters_per_degree(lat0):
    phi = math.radians(lat0)
    m_lat = 111132.954 - 559.822 * math.cos(2 * phi) + 1.175 * math.cos(4 * phi)
    m_lon = 111412.84 * math.cos(phi) - 93.5 * math.cos(3 * phi) + 0.118 * math.cos(5 * phi)
    return m_lon, m_lat


def main(argv) -> int:
    src, east, north, dst = Path(argv[0]), float(argv[1]), float(argv[2]), Path(argv[3])
    rows = json.loads(src.read_text(encoding="utf-8"))
    for r in rows:
        ring = []
        for lon, lat in r["footprint_lonlat"]:
            m_lon, m_lat = meters_per_degree(lat)
            ring.append([lon + east / m_lon, lat + north / m_lat])
        r["footprint_lonlat"] = ring
    dst.write_text(json.dumps(rows), encoding="utf-8")
    print(f"[shift] {len(rows)} footprints moved {east:+.3f} m east, {north:+.3f} m north -> {dst}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
