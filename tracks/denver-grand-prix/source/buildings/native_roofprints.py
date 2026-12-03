"""Denver GP buildings: the roofprints as DRCOG holds them. THE SOURCE STEP of the plan's footprints.

    python tracks/denver-grand-prix/source/buildings/native_roofprints.py tracks/denver-grand-prix <delivery folder>
    python tracks/denver-grand-prix/source/buildings/native_roofprints.py tracks/denver-grand-prix <delivery folder> --check
    python tracks/denver-grand-prix/source/buildings/native_roofprints.py tracks/denver-grand-prix <delivery folder> --verify-proj

The first writes source/buildings/drcog.cache.json; --check exits 1 unless that file is what the step writes; --verify-proj
recomputes every vertex from its state-plane coordinates with pyproj and prints the largest difference from the delivery's
own track-frame copy (pyproj is needed for that one only).

THE SOURCE. DRCOG Building Roofprints 2024 (CC BY 3.0), fetched by PLAYBOX Codex from DRCOG's map service in its NATIVE
spatial reference, EPSG:6428 (NAD83(2011) Colorado Central, US survey feet): all 2,218 roofprints with their 213 holes, in
five files and a manifest. Each ring comes twice: the state-plane coordinates as DRCOG holds them, and a track-frame copy
(east and north metres from the track origin, through the inverse Lambert projection with NO datum shift, then the
build's own metres per degree). The delivery is not in the repo; drcog.native.provenance.json names its six files by
sha256, and this step refuses a file that is not one of them.

WHY NATIVE. The track frame is NAD83(2011) longitude and latitude written down as WGS 84: the built road, the 2022 aerial,
the 2020 lidar and the reviewed kerb lines are in it. The same roofprints taken from the service as WGS 84 longitude and
latitude (the 11-25 pass: drcog.cache.served.json) stand 1.12 m off that frame, because the server applies a datum shift.
Native coordinates need none.

WHAT IT WRITES. One row per row of the as-served cache, in its order, with that row's key, class tag, height and source
line (the 11-25 pass's own), and from the native set:

    "geom"    the outer ring, [[lon, lat], ...] in the TRACK frame, 7 decimals, open, in the as-served ring's order
              (the native ring is the same vertices the other way round from the same start)
    "holes"   the inner rings the same way, where the source has them (a podium's cutout, a courtyard, a light well)
    "frame"   {"served_as": "track-frame", "how": "..."}: what frame the ring is in and how it is known to be

Before a row is taken its object id must be in the native set with the building id and the height drcog.table.json has.
Before anything is written the CROSS-CHECK must hold (check_registration.py): every as-served vertex moved by the
audits' vector lies within CROSS_TOL_M of the native vertex of the same index. Any miss stops the step; nothing is written.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_registration as cross  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.geometry.projection import _meters_per_degree  # noqa: E402  (the build's own lon/lat -> metres)

HERE = "source/buildings"
PROVENANCE = f"{HERE}/drcog.native.provenance.json"
TABLE = f"{HERE}/drcog.table.json"
HOW = "DRCOG native EPSG:6428, no datum shift (drcog.native.provenance.json)"
HEIGHT_TOL_M = 0.006      # the table rounds feet x 0.3048 to a centimetre


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def find(folder, name):
    hits = sorted(Path(folder).rglob(name))
    if len(hits) != 1:
        raise SystemExit(f"native_roofprints: {name} is in the delivery folder {len(hits)} times, not once")
    return hits[0]


def read_delivery(folder, prov):
    """({object_id: record}, manifest) from the delivery, every file checked against the provenance's sha256"""
    bad, nat, manifest = [], {}, None
    for f in prov["files"]:
        path = find(folder, f["file"])
        got = sha256(path)
        if got != f["sha256"]:
            bad.append(f"{f['file']} is not the delivered file (sha256 {got[:16]}..., recorded {f['sha256'][:16]}...)")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if f.get("manifest"):
            manifest = data
        else:
            for r in data:
                if r["object_id"] in nat:
                    bad.append(f"object id {r['object_id']} is in the delivery twice")
                nat[r["object_id"]] = r
    if bad:
        raise SystemExit("native_roofprints: refused, nothing written:\n  " + "\n  ".join(bad))
    return nat, manifest


def ring_lonlat(ring_en, origin, m_lon, m_lat):
    """a native ring's track-frame copy (east, north metres; closed, DRCOG's winding) -> [[lon, lat], ...] open, in the
    as-served ring's order: the same start, the other way round"""
    pts = [list(p) for p in ring_en]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    pts = [pts[0]] + pts[:0:-1]
    return [[round(origin[0] + p[0] / m_lon, cross.DECIMALS), round(origin[1] + p[1] / m_lat, cross.DECIMALS)] for p in pts]


def build(track, folder):
    """(rows, provenance, check summary): the cache's rows from the native set, refused unless every check holds"""
    track = Path(track)
    prov = json.loads((track / PROVENANCE).read_text(encoding="utf-8"))
    reg = json.loads((track / cross.REGISTRATION).read_text(encoding="utf-8"))
    served = json.loads((track / cross.SERVED).read_text(encoding="utf-8"))
    table = {t["key"]: t for t in json.loads((track / TABLE).read_text(encoding="utf-8"))}
    nat, manifest = read_delivery(folder, prov)
    origin = manifest["operations"]["origin"]
    m_lon, m_lat = _meters_per_degree(origin[1])
    bad = []
    if list(origin) != list(reg["origin_lon_lat"]) or [m_lon, m_lat] != list(manifest["operations"]["metres_per_degree"]):
        bad.append(f"the delivery's track frame (origin {origin}, metres per degree {manifest['operations']['metres_per_degree']}) "
                   f"is not the build's ({reg['origin_lon_lat']}, {[m_lon, m_lat]})")
    rows = []
    for s in served:
        k = s["key"]
        n = nat.get(int(k[len("drcog"):]))
        if n is None:
            bad.append(f"{k}: not in the native set")
            continue
        t = table.get(k)
        if t is None or t["building_id"] != n["building_id"] or abs(t["drcog_height_m"] - n["height_m"]) > HEIGHT_TOL_M:
            bad.append(f"{k}: the native set has it in building {n['building_id']} at {n['height_m']} m, the table "
                       f"{None if t is None else (t['building_id'], t['drcog_height_m'])}")
            continue
        if len(n["parts"]) != 1:
            bad.append(f"{k}: {len(n['parts'])} parts in the native set; a row is one polygon")
            continue
        part = n["parts"][0]
        row = {f: s[f] for f in s if f not in ("geom", "holes", "frame")}
        row["geom"] = ring_lonlat(part["exterior"]["track_EN_m"], origin, m_lon, m_lat)
        if part.get("holes"):
            row["holes"] = [ring_lonlat(h["track_EN_m"], origin, m_lon, m_lat) for h in part["holes"]]
        row["frame"] = {"served_as": cross.TRACK_FRAME, "how": HOW}
        rows.append(row)
    res = cross.compare(served, rows, reg) if not bad else None
    if res is not None:
        bad += res["refusals"]
        over = sum(1 for d in res["dist_m"] if d > cross.CROSS_TOL_M)
        if over:
            bad.append(f"the cross-check fails: {over} vertices of the as-served rings moved by the audits' vector are more than "
                       f"{cross.CROSS_TOL_M} m from the native vertex of the same index (the worst {max(res['dist_m']):.3f} m)")
    if bad:
        raise SystemExit("native_roofprints: refused, nothing written:\n  " + "\n  ".join(bad[:40]))
    return rows, prov, cross.summary(res), nat


def verify_proj(nat, manifest_origin):
    """the largest difference (m) between the delivery's track-frame copy and this machine's own inverse projection of the
    state-plane ring, over every vertex of every ring. EPSG:6428 -> EPSG:6318 is the projection alone: one datum."""
    from pyproj import Transformer
    tr = Transformer.from_crs(6428, 6318, always_xy=True)
    m_lon, m_lat = _meters_per_degree(manifest_origin[1])
    worst, n = 0.0, 0
    for r in nat.values():
        for part in r["parts"]:
            for ring in [part["exterior"]] + list(part.get("holes") or []):
                lon, lat = tr.transform([p[0] for p in ring["state_plane_6428_usft"]], [p[1] for p in ring["state_plane_6428_usft"]])
                for lo, la, en in zip(lon, lat, ring["track_EN_m"]):
                    worst = max(worst, abs((lo - manifest_origin[0]) * m_lon - en[0]), abs((la - manifest_origin[1]) * m_lat - en[1]))
                    n += 1
    return worst, n


def main(argv):
    track, folder = Path(argv[1]), Path(argv[2])
    rows, prov, check, nat = build(track, folder)
    text = cross.json.dumps(rows, indent=0)        # the 11-25 pass's own serialisation of the cache
    dst = track / cross.CACHE
    said = (f"{len(rows)} rows, {sum(len(r['geom']) for r in rows):,} vertices, {sum(len(r.get('holes') or []) for r in rows)} holes in "
            f"{sum(1 for r in rows if r.get('holes'))} rows; cross-check: {check['vertices']:,} vertices, the as-served ring moved by the "
            f"vector is within {check['distance_m']['max']} m of the native one everywhere (median {check['distance_m']['median']} m)")
    if "--verify-proj" in argv:
        worst, n = verify_proj(nat, prov["track_frame"]["origin_lon_lat"])
        print(f"native_roofprints: {n:,} vertices of all {len(nat)} roofprints: the delivery's track-frame copy is within "
              f"{worst:.6f} m of this machine's own inverse projection of the state-plane ring")
        return 0
    if "--check" in argv:
        if not dst.exists() or dst.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            print("native_roofprints: source/buildings/drcog.cache.json is NOT what the step writes from the delivery")
            return 1
        print(f"native_roofprints: source/buildings/drcog.cache.json is what the step writes ({said})")
        return 0
    dst.write_text(text, encoding="utf-8")
    prov["taken_here"] = {"rows": len(rows), "holes": sum(len(r.get("holes") or []) for r in rows),
                          "rows_with_holes": sum(1 for r in rows if r.get("holes")),
                          "not_rows": sorted(set(nat) - {int(r["key"][len("drcog"):]) for r in rows}),
                          "_not_rows": "object ids in the native set with no row: the held polygons (drcog.held.json)"}
    prov["cross_check_vector_against_native"] = check
    (track / PROVENANCE).write_text(json.dumps(prov, indent=1) + "\n", encoding="utf-8")
    print(f"native_roofprints: wrote source/buildings/drcog.cache.json: {said}; sha256 (LF) "
          f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
