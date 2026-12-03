"""Does each measured building stand where, and as tall as, its source says? (opt-in gate; 2026-12-02, Denver first)

READ-ONLY on the gate OBJ (data/track.obj, kn5_to_gate_obj of the shipped road kn5; L5: the artifact, never the data
that placed it). tools/house_gate.py counts shells and tools/house_seat_check.py reads a building against the ground under
it; neither compares a built building with the source it was planned from. This one does, for the rows of every blocks
group that says ``"measured": true`` (track.config.json scenery.bespoke.blocks, tools/measured_massing.py):

    FOOTPRINT   the built roof over a row against the row's own polygon: intersection over union, by scanlines every
                SCAN_M. The roof over a row is the ROOFTOP_* triangles whose centre lies inside its outline, taken one
                LEVEL at a time (a flat roof IS its walls' ring at one height) and the best-fitting level kept: so a
                tower standing inside its podium's outline, or a neighbour of the same height sharing a wall, is not
                read as this row's roof. Under IOU_MIN: the building is missing, displaced or another shape.
    ROOF        the built roof's height against the row's measured roof elevation (ground_navd88_m + wall_h_m, less the
                origin's elevation). Off by more than ROOF_TOL_M, or a roof that is not level within FLAT_M: wrong.
    ROAD        every wall and collider vertex (BUILDING_* / FARBLOCK_* / 1WALL_TILTUP*) inside a measured row's
                box, and the row's own outline walked every WALK_M, against the built road and kerb triangles under
                them (1ROAD* / 1KERB*): none may stand on either.
    EXTRA       a built roof no measured row accounts for. Gated only when every blocks group is measured and the
                config stands no other building; otherwise counted and printed.
    PITCHED     (2026-12-03) a row carrying a measured pitched roof (its roof_fit: tools/measured_roofs.py) is not one level,
                so FOOTPRINT and ROOF are read against its fitted planes instead: the built roof triangles over its outline
                whose every vertex lies within roofs.PLANE_TOL_M of the fitted roof, their IoU with the row's polygon, and
                the highest and lowest built point against the fit's ridge and eave. A LEVEL roof over such a row is said as
                what it is, a flat stand-in, and fails.
    HELD        a row that is held (its own "hold", a roof not measured flat, a measured rim: tools/measured_massing.py
                hold_of) and that the group's accept_holds does not name must NOT be built: a roof over its outline at
                its measured elevation fails the gate. Held and accepted, it is judged as any row and its hold and the
                reason are printed. An acceptance that accepts nothing (not held, or not a row) fails too.

    python tools/building_gate.py <project> [--obj <gate obj>] [--json <out>]

Exit 1 when any row fails FOOTPRINT or ROOF, any wall stands on a road or kerb, or (where gated) a roof is extra. No
measured group in the config: nothing is judged, exit 0, and the report says so. Every row is printed with its numbers
whether it passes or not (L12). Frame: local, x = E, y = up, z = N.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measured_massing as massing  # noqa: E402
import measured_roofs as roofs  # noqa: E402  (2026-12-03: a row carrying a measured pitched roof is judged against its planes)

IOU_MIN = 0.98        # [invented] a flat roof is its own ring triangulated, so a standing building reads 1.00 less the
                      # scanline's error (about SCAN_M x the outline's length / the area); 0.98 leaves room for the
                      # exporter's 1 cm welds on a 10 m footprint and for nothing else
ROOF_TOL_M = 0.30     # [invented] the same as tools/house_seat_check.py SET_IN_TOL_M, a declared deck's tolerance there
FLAT_M = 0.02         # [invented] a measured roof is one level: its built vertices within this of each other
SCAN_M = 0.05         # the scanline spacing
MAX_ON_ROAD = 0       # a wall vertex over a built road triangle
MAX_ON_KERB = 0       # ... or over a kerb / edge-strip triangle
ROOF = ("ROOFTOP",)
WALLS = ("BUILDING", "FARBLOCK", "1WALL_TILTUP")
ROADS = ("1ROAD",)
KERBS = ("1KERB",)
CELL = 8.0            # triangle bucket (m)
WELD = 2              # decimals: faces are re-joined through positions within 1 cm (the exporter splits vertices per face)
BOX_PAD_M = 0.5       # a row's box grown by this when looking for its roof and its walls
LEVEL_M = 0.02        # roof triangles within this of each other in height are one level
HELD_BUILT_IOU = 0.25  # [invented] a roof over this share of a HELD row's outline, at its measured elevation, is that row built
LEVELS_TRIED = 4      # the largest levels over a row that are tried for its roof
WALK_M = 0.5          # the row's outline is walked at this spacing for the ROAD check (a long wall has no vertex mid-span)


def measured_rows(proj: Path):
    """(rows, problems, every blocks group is measured and nothing else is stood): the checked rows of every measured group"""
    cfg = json.loads((proj / "track.config.json").read_text(encoding="utf-8"))
    spec = (cfg.get("scenery") or {}).get("bespoke") or {}
    groups = spec.get("blocks") or []
    rows, bad = [], []
    for g in groups:
        if not massing.is_measured(g):
            continue
        why_g = massing.check_group(g)
        if why_g:
            bad += [f"{g.get('file') or 'a measured blocks group'}: {w}" for w in why_g]
            continue
        mine = []
        for b in json.loads((proj / g["file"]).read_text(encoding="utf-8")):
            why, row = massing.check_row(b)
            if why:
                bad.append(why)
            else:
                mine.append(dict(row, building=b.get("building")))
        bad += [f"{g['file']}: {w}" for w in massing.stale_acceptances(mine, g)]
        acc = massing.accepted(g)
        for row in mine:
            row["_hold"] = massing.hold_of(row)
            row["_accepted"] = acc.get(row["key"]) if row["_hold"] else None
        rows += mine
    only = bool(groups) and all(massing.is_measured(g) for g in groups) and not spec.get("buildings")
    return rows, bad, only


def read_obj(path: Path):
    """(vertices, {kind: [faces]}) for the four kinds of mesh the gate reads"""
    V, faces = [], {"roof": [], "wall": [], "road": [], "kerb": []}
    cur = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            c = line[:2]
            if c == "v ":
                p = line.split()
                V.append((float(p[1]), float(p[2]), float(p[3])))
            elif c == "f ":
                if cur is not None:
                    cur.append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])
            elif c in ("o ", "g "):
                u = line[2:].strip().upper()
                cur = (faces["roof"] if u.startswith(ROOF) else faces["wall"] if u.startswith(WALLS)
                       else faces["road"] if u.startswith(ROADS) else faces["kerb"] if u.startswith(KERBS) else None)
    return V, faces


def islands(V, faces):
    """faces joined through shared positions (1 cm): [[face, ...], ...]"""
    key = lambda i: (round(V[i][0], WELD), round(V[i][1], WELD), round(V[i][2], WELD))
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for fc in faces:
        k0 = find(key(fc[0]))
        for v in fc[1:]:
            k = find(key(v))
            if k != k0:
                parent[k] = k0
    out = {}
    for fc in faces:
        out.setdefault(find(key(fc[0])), []).append(fc)
    return list(out.values())


class Under:
    """is there a triangle of these faces under (x, z)? pure python buckets"""

    def __init__(self, V, faces, boxes):
        self.b = {}
        for fc in faces:
            for k in range(1, len(fc) - 1):
                t = (V[fc[0]], V[fc[k]], V[fc[k + 1]])
                x0, x1 = min(p[0] for p in t), max(p[0] for p in t)
                z0, z1 = min(p[2] for p in t), max(p[2] for p in t)
                if not any(x1 >= b[0] and x0 <= b[1] and z1 >= b[2] and z0 <= b[3] for b in boxes):
                    continue
                for i in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
                    for j in range(int(math.floor(z0 / CELL)), int(math.floor(z1 / CELL)) + 1):
                        self.b.setdefault((i, j), []).append(t)

    def at(self, x, z):
        for a, b, c in self.b.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))), ()):
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-12:
                continue
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            if l1 >= -1e-9 and l2 >= -1e-9 and 1.0 - l1 - l2 >= -1e-9:
                return True
        return False


def run(proj: Path, obj: Path | None = None):
    rows, bad, only = measured_rows(proj)
    rep = {"obj": str(obj or proj / "data" / "track.obj"), "measured_rows": len(rows), "refused_rows": bad,
           "limits": {"IOU_MIN": IOU_MIN, "ROOF_TOL_M": ROOF_TOL_M, "FLAT_M": FLAT_M, "SCAN_M": SCAN_M,
                      "MAX_ON_ROAD": MAX_ON_ROAD, "MAX_ON_KERB": MAX_ON_KERB}}
    if not rows and not bad:
        rep.update({"verdict": "NOT ASKED", "rows": []})
        return rep
    origin = json.loads((proj / "data" / "centerline.local.json").read_text(encoding="utf-8"))["origin"]
    xy = massing.to_xy(origin)
    elev0 = float(origin.get("elev_m", 0.0))
    V, faces = read_obj(obj or proj / "data" / "track.obj")
    # every roof triangle: its plan corners, its height, the island (faces joined by position) it belongs to, bucketed by
    # its centre so a row looks only at the triangles near it
    tris, cells, n_islands = [], {}, 0
    for k, fs in enumerate(islands(V, faces["roof"])):
        n_islands += 1
        for fc in fs:
            for j in range(1, len(fc) - 1):
                a3, b3, c3 = V[fc[0]], V[fc[j]], V[fc[j + 1]]
                cx, cz = (a3[0] + b3[0] + c3[0]) / 3, (a3[2] + b3[2] + c3[2]) / 3
                cells.setdefault((int(math.floor(cx / CELL)), int(math.floor(cz / CELL))), []).append(len(tris))
                tris.append(([(a3[0], a3[2]), (b3[0], b3[2]), (c3[0], c3[2])], (a3[1], b3[1], c3[1]), k, cx, cz))
    claimed = set()                                        # islands some row's roof was read from
    out = []
    boxes = []
    for r in rows:
        ring = [xy(p) for p in r["footprint_lonlat"]]
        box = (min(p[0] for p in ring) - BOX_PAD_M, max(p[0] for p in ring) + BOX_PAD_M,
               min(p[1] for p in ring) - BOX_PAD_M, max(p[1] for p in ring) + BOX_PAD_M)
        boxes.append(box)
        want = massing.roof_z(r, elev0)
        levels = {}                                        # height level -> the triangles over this row at it
        for i in range(int(math.floor(box[0] / CELL)), int(math.floor(box[1] / CELL)) + 1):
            for j in range(int(math.floor(box[2] / CELL)), int(math.floor(box[3] / CELL)) + 1):
                for ti in cells.get((i, j), ()):
                    tri, ys, _k, cx, cz = tris[ti]
                    if massing.in_ring(ring, cx, cz):
                        levels.setdefault(round(sum(ys) / 3 / LEVEL_M), []).append(ti)
        best = None
        area = lambda ids: sum(abs(massing._shoelace(tris[ti][0])) for ti in ids)
        for lvl, ids in sorted(levels.items(), key=lambda kv: -area(kv[1]))[:LEVELS_TRIED]:
            v = massing.iou(ring, [tris[ti][0] for ti in ids], SCAN_M)
            if best is None or v > best[0]:
                best = (v, ids)
        row = {"key": r["key"], "building": r.get("building"), "source": r["source"], "wall_h_m": r["wall_h_m"],
               "area_m2": round(massing.ring_area(ring), 1), "roof_z_want": round(want, 3),
               "roof_form": r["roof_form"], "hold": r["_hold"], "hold_accepted_because": r["_accepted"]}
        if r["_hold"] and not r["_accepted"]:
            # held and not accepted: nothing may stand for it. "Built" = a roof level over its outline AT its measured
            # elevation (a podium's roof running under a held tower's outline is another height and is not it)
            stood = None
            for lvl, ids in levels.items():
                if abs(lvl * LEVEL_M - want) <= ROOF_TOL_M:
                    v = massing.iou(ring, [tris[ti][0] for ti in ids], SCAN_M)
                    stood = v if stood is None or v > stood else stood
            if roofs.is_pitched(r):                        # ... or, for a held pitched row, a roof on its fitted planes
                j = roofs.judge_built(r, ring, [tris[ti][:3] for ids in levels.values() for ti in ids], want - r["wall_h_m"], xy,
                                      lambda a, b: massing.iou(a, b, SCAN_M), IOU_MIN)
                stood = j["iou"] if stood is None or j["iou"] > stood else stood
            built = stood is not None and stood >= HELD_BUILT_IOU
            row.update({"held_not_built": not built, "iou": round(stood or 0.0, 4), "roof_z_built": None, "roof_err_m": None,
                        "roof_spread_m": None,
                        "why": (f"HELD and built anyway (a roof over {stood:.0%} of its outline at its measured elevation); "
                                f"the config accepts no reason for it. Hold: {r['_hold']}") if built else None})
            row["_ring"] = ring
            row["_skip_walls"] = True
            out.append(row)
            continue
        if roofs.is_pitched(r):
            # a measured pitched roof: every roof triangle over the outline against the row's fitted planes (not one level)
            j = roofs.judge_built(r, ring, [tris[ti][:3] for ids in levels.values() for ti in ids], want - r["wall_h_m"], xy,
                                  lambda a, b: massing.iou(a, b, SCAN_M), IOU_MIN)
            claimed.update(j.pop("islands"))
            row.update(j)
        elif best is None or best[0] <= 0.0:
            row.update({"iou": 0.0, "roof_z_built": None, "roof_err_m": None, "roof_spread_m": None,
                        "why": "no built roof over its outline"})
        else:
            ys = [y for ti in best[1] for y in tris[ti][1]]
            built, spread = sum(ys) / len(ys), max(ys) - min(ys)
            claimed.update(tris[ti][2] for ti in best[1])
            err = built - want
            why = []
            if best[0] < IOU_MIN:
                why.append(f"footprint IoU {best[0]:.3f} < {IOU_MIN}")
            if abs(err) > ROOF_TOL_M:
                why.append(f"roof {err:+.2f} m off its measured elevation (> {ROOF_TOL_M} m)")
            if spread > FLAT_M:
                why.append(f"roof not level ({spread:.2f} m)")
            row.update({"iou": round(best[0], 4), "roof_z_built": round(built, 3), "roof_err_m": round(err, 3),
                        "roof_spread_m": round(spread, 3), "why": "; ".join(why) or None})
        row["_ring"] = ring
        out.append(row)
    # the walls inside each row's outline, against the built road and kerb under them
    road, kerb = Under(V, faces["road"], boxes), Under(V, faces["kerb"], boxes)
    wall_pts = {(round(V[i][0], WELD), round(V[i][2], WELD)) for fc in faces["wall"] for i in fc}
    on_road = on_kerb = judged = 0
    for row, box in zip(out, boxes):
        if row.pop("_skip_walls", False):                  # a held row that is not built has no walls to read
            row.update({"wall_points": 0, "on_road": 0, "on_kerb": 0})
            del row["_ring"]
            continue
        mine = [p for p in wall_pts if box[0] <= p[0] <= box[1] and box[2] <= p[1] <= box[3]]
        ring = row["_ring"]
        for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / WALK_M))
            mine += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n)]
        r_hits = [p for p in mine if road.at(p[0], p[1])]
        k_hits = [p for p in mine if kerb.at(p[0], p[1])]
        row.update({"wall_points": len(mine), "on_road": len(r_hits), "on_kerb": len(k_hits)})
        if r_hits or k_hits:
            row["why"] = "; ".join(filter(None, [row.get("why"), f"{len(r_hits)} wall point(s) on the road, {len(k_hits)} on a kerb"]))
        judged += len(mine)
        on_road += len(r_hits)
        on_kerb += len(k_hits)
        del row["_ring"]
    extra = [k for k in range(n_islands) if k not in claimed]
    failed = [r for r in out if r.get("why")]
    hard_extra = only and bool(extra)
    rep.update({
        "rows": out, "roof_islands_built": n_islands, "extra_roofs": len(extra), "extra_roofs_gated": only,
        "held_not_built": sum(1 for r in out if r.get("held_not_built")),
        "held_accepted": sum(1 for r in out if r.get("hold") and r.get("hold_accepted_because")),
        "iou_min": min((r["iou"] for r in out if not r.get("held_not_built")), default=None),
        "roof_err_m": {"min": min((r["roof_err_m"] for r in out if r["roof_err_m"] is not None), default=None),
                       "max": max((r["roof_err_m"] for r in out if r["roof_err_m"] is not None), default=None)},
        "wall_points_judged": judged, "on_road": on_road, "on_kerb": on_kerb, "failed_rows": len(failed),
        "verdict": "PASS" if not (failed or bad or hard_extra or on_road > MAX_ON_ROAD or on_kerb > MAX_ON_KERB) else "FAIL"})
    return rep


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("--"):
        raise SystemExit(__doc__)
    proj = Path(argv[0])
    obj = Path(argv[argv.index("--obj") + 1]) if "--obj" in argv else None
    out = Path(argv[argv.index("--json") + 1]) if "--json" in argv else None
    rep = run(proj, obj)
    if rep["verdict"] == "NOT ASKED":
        print("[buildings] no blocks group says \"measured\": nothing to judge")
    else:
        for w in rep["refused_rows"]:
            print(f"[buildings] refused: {w}")
        for r in rep["rows"]:
            if r.get("held_not_built"):
                print(f"[buildings] {r['key']}: HELD, not built (as it should be): {r['hold']}")
                continue
            if r.get("hold") and r.get("hold_accepted_because"):
                print(f"[buildings] {r['key']}: held ({r['hold']}); built because the config accepts it: {r['hold_accepted_because']}")
            err = "-" if r["roof_err_m"] is None else f"{r['roof_err_m']:+.3f}"
            print(f"[buildings] {r['key']}: {r['area_m2']} m2, wall {r['wall_h_m']} m; IoU {r['iou']:.4f}; roof {err} m off its "
                  f"measured elevation; {r['wall_points']} wall points, {r['on_road']} on the road, {r['on_kerb']} on a kerb"
                  + (f"  <-- {r['why']}" if r.get("why") else ""))
        print(f"[buildings] {rep['measured_rows']} measured row(s): {rep['held_not_built']} held and not built, "
              f"{rep['held_accepted']} held and accepted by the config; {rep['failed_rows']} failed; IoU min {rep['iou_min']} "
              f"(floor {IOU_MIN}); roof error {rep['roof_err_m']['min']} .. {rep['roof_err_m']['max']} m (within {ROOF_TOL_M}); "
              f"{rep['on_road']} wall point(s) on the road, {rep['on_kerb']} on a kerb, of {rep['wall_points_judged']}; "
              f"{rep['extra_roofs']} built roof(s) no row accounts for ({'gated' if rep['extra_roofs_gated'] else 'counted, not gated'})")
        print(f"[buildings] {rep['verdict']}")
    if out:
        out.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 0 if rep["verdict"] in ("PASS", "NOT ASKED") else 1


if __name__ == "__main__":
    sys.exit(main())
