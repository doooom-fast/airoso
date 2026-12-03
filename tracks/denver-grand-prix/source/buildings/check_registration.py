"""Denver GP buildings: THE CROSS-CHECK of the roofprints' frame. The as-served rings moved by the audits' vector must be
the native rings.

    python tracks/denver-grand-prix/source/buildings/check_registration.py tracks/denver-grand-prix      exit 1 past CROSS_TOL_M

WHY THERE ARE TWO PLACEMENTS. The 11-25 pass took the roofprints from DRCOG's map service as WGS 84 longitude and
latitude (drcog.cache.served.json, kept as fetched). The server gets there from its native EPSG:6428 through NAD83 to
ITRF00 (epoch 1997.0). The track frame is NAD83(2011) longitude and latitude written down as WGS 84: the built road, the
2022 aerial, the 2020 lidar and the reviewed kerb lines are in it. So a ring as served stands 0.866 m west and 0.713 m
north of where it belongs against the road (1.12 m). drcog.registration.json states that vector and its evidence.

WHAT THE PLAN USES. Not the vector. drcog.cache.json holds the rings fetched NATIVELY (native_roofprints.py), which need no
datum shift at all. The vector is kept for one thing: this check, which is independent of the native fetch. Every vertex
of every as-served ring, moved by the vector, must lie within CROSS_TOL_M of the same vertex of the native ring.

    to_track_frame(ring, reg)   an as-served ring moved by the registration's vector (7 decimals, as the source)
    as_served(ring, reg)        the reverse
    compare(served, cache, reg) the distribution of the vertex-to-vertex differences
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.geometry.projection import _meters_per_degree  # noqa: E402  (the build's own lon/lat -> metres)

HERE = "source/buildings"
REGISTRATION = f"{HERE}/drcog.registration.json"
SERVED = f"{HERE}/drcog.cache.served.json"
CACHE = f"{HERE}/drcog.cache.json"
DECIMALS = 7           # the source's own: 1e-7 degrees is about a centimetre
CROSS_TOL_M = 0.03     # the brief's "within a few centimetres": two 7-decimal roundings (up to 1.1 cm) and the 5 mm
                       # between the audits' vector and the server's own shift leave about 1.5 cm
SERVED_AS = "drcog-map-service-wgs84"
TRACK_FRAME = "track-frame"


def degrees(reg):
    """(d_lon, d_lat): the registration's translation in degrees, by the build's metres per degree at the track origin"""
    m_lon, m_lat = _meters_per_degree(reg["origin_lon_lat"][1])
    return reg["east_m"] / m_lon, reg["north_m"] / m_lat


def to_track_frame(ring, reg):
    """an as-served ring -> the same ring in the track frame, by the vector"""
    d_lon, d_lat = degrees(reg)
    return [[round(p[0] + d_lon, DECIMALS), round(p[1] + d_lat, DECIMALS)] for p in ring]


def as_served(ring, reg):
    """a track-frame ring -> where the service had it (within the rounding; the as-served file is the exact record)"""
    d_lon, d_lat = degrees(reg)
    return [[round(p[0] - d_lon, DECIMALS), round(p[1] - d_lat, DECIMALS)] for p in ring]


def check_registration(reg):
    """refusals for a registration that is not a plain, declared translation with its evidence"""
    out = []
    if reg.get("served_as") != SERVED_AS:
        out.append(f"served_as is {reg.get('served_as')!r}: this vector is for {SERVED_AS!r} only")
    for k in ("east_m", "north_m"):
        v = reg.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            out.append(f"{k} is a number of metres")
    if not out and reg["east_m"] == 0 and reg["north_m"] == 0:
        out.append("a vector of 0, 0 moves nothing")
    if len(reg.get("evidence") or []) < 2:
        out.append("the registration names its evidence: at least two independent audits")
    return out


def compare(served, cache, reg):
    """the as-served rows moved by the vector against the cache's rows, vertex by vertex in ring order (outer rings and
    holes). Returns {"rows", "vertices", "east_m": [...], "north_m": [...], "dist_m": [...], "refusals": [...]}; the
    differences are vector-moved minus cache."""
    m_lon, m_lat = _meters_per_degree(reg["origin_lon_lat"][1])
    by = {r["key"]: r for r in cache}
    east, north, dist, bad = [], [], [], []
    for s in served:
        c = by.get(s["key"])
        if c is None:
            bad.append(f"{s['key']}: as served, and not in the cache")
            continue
        pairs = [(s["geom"], c["geom"])]
        sh, ch = s.get("holes") or [], c.get("holes") or []
        if len(sh) != len(ch):
            bad.append(f"{s['key']}: {len(sh)} hole(s) as served, {len(ch)} in the cache")
        pairs += list(zip(sh, ch))
        for a, b in pairs:
            if len(a) != len(b):
                bad.append(f"{s['key']}: a ring of {len(a)} points as served, {len(b)} in the cache")
                continue
            for p, q in zip(to_track_frame(a, reg), b):
                de, dn = (p[0] - q[0]) * m_lon, (p[1] - q[1]) * m_lat
                east.append(de)
                north.append(dn)
                dist.append(math.hypot(de, dn))
    extra = sorted(set(by) - {s["key"] for s in served})
    if extra:
        bad.append(f"{len(extra)} cache row(s) with no as-served row: {extra[:5]}")
    return {"rows": len(served), "vertices": len(dist), "east_m": east, "north_m": north, "dist_m": dist, "refusals": bad}


def pct(v, q):
    s = sorted(v)
    return s[min(len(s) - 1, int(round(q / 100 * (len(s) - 1))))]


def summary(res):
    d, e, n = res["dist_m"], res["east_m"], res["north_m"]
    return {"rows": res["rows"], "vertices": res["vertices"],
            "distance_m": {"median": round(pct(d, 50), 4), "p95": round(pct(d, 95), 4), "p99": round(pct(d, 99), 4), "max": round(max(d), 4)},
            "east_m": {"median": round(pct(e, 50), 4), "min": round(min(e), 4), "max": round(max(e), 4)},
            "north_m": {"median": round(pct(n, 50), 4), "min": round(min(n), 4), "max": round(max(n), 4)},
            "over_tolerance": sum(1 for x in d if x > CROSS_TOL_M), "tolerance_m": CROSS_TOL_M}


def main(argv):
    track = Path(argv[1])
    reg = json.loads((track / REGISTRATION).read_text(encoding="utf-8"))
    bad = check_registration(reg)
    if bad:
        raise SystemExit("check_registration: refused:\n  " + "\n  ".join(bad))
    res = compare(json.loads((track / SERVED).read_text(encoding="utf-8")),
                  json.loads((track / CACHE).read_text(encoding="utf-8")), reg)
    s = summary(res)
    print(f"check_registration: {s['rows']} as-served rows moved {reg['east_m']:+} m east, {reg['north_m']:+} m north against the "
          f"native rings, {s['vertices']:,} vertices in ring order: distance median {s['distance_m']['median']} m, p95 "
          f"{s['distance_m']['p95']} m, max {s['distance_m']['max']} m; east median {s['east_m']['median']:+} m "
          f"({s['east_m']['min']:+} .. {s['east_m']['max']:+}), north median {s['north_m']['median']:+} m "
          f"({s['north_m']['min']:+} .. {s['north_m']['max']:+}); {s['over_tolerance']} over {CROSS_TOL_M} m")
    for w in res["refusals"]:
        print(f"check_registration: {w}")
    return 1 if res["refusals"] or s["over_tolerance"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
