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
    AUTHORITY   (2026-12-03) the rows are not their own authority. The group's "authority" names the buildings the block
                declares and the tables its rows come from, each pinned by sha256; the expected rows are derived from
                those tables (tools/measured_massing.py expected_rows: joined on roofprint key AND building id) and the
                rows file must be exactly that set (compare_rows). A table that is not its pinned file, a row whose id,
                building, footprint, height, ground or hold is not the tables', a roofprint of a declared building
                missing from the rows (built or held), a row twice, or a row no declared building has: each fails.
                The built scene is judged against the DERIVED rows, not the file.
    WALLS       every built row's visible walls (BUILDING_* / FARBLOCK_*) round its own outline at its roof level: the
                outline walked every WALK_M, each point within EDGE_TOL_M of a level wall edge at that height.
    COLLIDER    the same for its collider (1WALL_TILTUP*), each building on its own: a row whose outline comes within
                COLLIDER_REQUIRED_M of the lap must have its collider round WALL_COVER_MIN of its outline. One
                building's collider never stands in for another's. And the ground under it: the outline sampled every
                WALK_M of its length, each sample over a built ground triangle (1GRASS* / 1ROAD* / 1KERB*) whose
                longest edge is no more than the group's collider_tri_m (the author's rule, read back off the artifact):
                a collider with no ground under a sample, or over a coarser triangle than the config allows, fails.
    PITCHED     (2026-12-03) a row carrying a measured pitched roof (its roof_fit: tools/measured_roofs.py) is not one level,
                so FOOTPRINT and ROOF are read against its fitted planes instead: the built roof triangles over its outline
                that lie in ONE fitted plane, their IoU with the row's polygon, and the highest and lowest built point
                against the fit's ridge and eave. A triangle lies in a plane when its three corners are within
                roofs.PLANE_TOL_M of that SAME plane and the plane is the fitted roof all over it: sampled on a
                barycentric grid of roofs.GRID_N subdivisions (136 points) and read exactly where the fitted ridge cuts
                it. Corners on two different planes, or a triangle running past a ridge, fails and is named with where
                (after PLAYBOX Codex's control: a gable re-triangulated across its ridge, every vertex on the planes,
                passed with a plane error of 0.000 and sagged 1.75 m inside). A LEVEL roof over such a row is said as
                what it is, a flat stand-in, and fails.
    CAR HEIGHT  (2026-12-03, after PLAYBOX Codex's fifth control: the collider's lower vertices raised 2.8 m off the
                ground with its top left in place passed, because the two checks above read the roof-level outline and
                the ground separately.) The ACTUAL triangles, just above their own ground: at every sample of the
                outline the collider must be there at the built ground under that sample + each of CAR_HEIGHTS_M (the
                plane at that height cuts one of its triangles within EDGE_TOL_M of the sample). Under WALL_COVER_MIN of
                the samples at either height: a car would pass under or through it. The same is asked of the visible
                walls (BUILDING_* / FARBLOCK_*) wherever there is built ground under the sample: a wall that floats, or
                has a band missing on one face, is the same defect to the eye. tools/house_seat_check.py reads a
                building's lowest ring against the ground and does not see a gap at car height on one face.
    NO OPENING  (2026-12-03, after PLAYBOX Codex's sixth control: a 2.60 m clear opening cut in one collider face of a
                390-sample outline passed, because 98 % of a long outline can be there while a car-sized gap stands
                open.) A share says nothing about where the missing part is, so beside it: the LONGEST RUN of
                consecutive outline at which the mesh is missing at car height. Every face of the outline is walked on
                its own every GAP_STEP_M; a sample finds the mesh within GAP_TOL_M at the built ground under it + each of
                CAR_HEIGHTS_M; consecutive misses are one run, round a corner too. A run longer than GAP_MAX_M fails, and
                the message names the building, the face, the run's length and where it is. For the collider: a car
                could enter there. For the visible walls, by the same bound: measured massing stands closed prisms with
                no doors or passages, so an opening in a wall at car height is a hole in the building whether or not
                the collider behind it is whole. A sample past GAP_TOL_M of an opening's ends is what counts, so an
                opening reads up to 2 x GAP_TOL_M shorter than it is: the bound refuses every opening a tyre's width
                (0.2 m) or more, read as 0.1 m or more.
    FRAME       (2026-12-03) every row says what frame its footprint was served in (tools/measured_massing.py
                check_frame), and the rows take it from the pinned cache table. A row with no frame, an unknown one, or a
                source known to be displaced (DRCOG's map service as WGS 84: 1.12 m off Denver's road) with no correction
                recorded is refused. The gate is BLIND to a block that is off the road by one vector: it compares the
                build with the rows, and both carry the same longitude and latitude. This is the check it can make.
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
EDGE_TOL_M = 0.10     # [invented] a wall or collider edge within this of the outline is on it (the collider stands 0.03 m inside)
WALL_COVER_MIN = 0.98  # [invented] the share of a built row's outline its walls, and its collider, must stand round
COLLIDER_REQUIRED_M = 50.0  # [invented] a built row this near the lap must have a collider (the author stands one within
                      # its COLLIDER_REACH_M 60 m by a coarser reading of the distance; between the two it is reported only)
CAR_HEIGHTS_M = (0.50, 1.20)  # the heights over its own ground at which a collider, and a wall, must be there: a bumper
                      # and a roofline. PLAYBOX Codex's control read these two; the gate takes them as given
GAP_MAX_M = 0.10      # [invented] the longest run of outline a collider, or a wall, may be READ missing from at car height.
                      # From what a car needs, not from what passes today (a sound skirt reads 0): a car is about 1.8 m
                      # wide and its tyre 0.2 to 0.3 m, so the narrowest opening that matters is a tyre's, 0.2 m: a wheel
                      # or a car's corner could enter it. An opening reads up to 2 x GAP_TOL_M = 0.1 m shorter than it is,
                      # so the bound on the read run is 0.2 - 0.1. Every opening of 0.23 m or more fails; none under
                      # 0.15 m does; between them it depends on where the samples fall
GAP_STEP_M = 0.025    # [invented] the gap rule's own sample spacing: a quarter of the bound (WALK_M 0.5 m cannot see it)
GAP_TOL_M = 0.05      # [invented] a gap sample finds the mesh within this. The author stands every collider vertex 0.03 m
                      # from its outline vertex (COLLIDER_INSET_M, toward the centroid), so a sound collider is within
                      # 0.03 m of every point of the outline, whatever the corner; 0.05 leaves the exporter 2 cm. Tighter
                      # than EDGE_TOL_M, so that an opening is not blurred shut
GAPS_LISTED = 12      # the report lists this many runs per mesh, longest first
COLLIDER = ("1WALL_TILTUP",)
SHELL = ("BUILDING", "FARBLOCK")
GRASS = ("1GRASS",)
LEVELS_TRIED = 4      # the largest levels over a row that are tried for its roof
WALK_M = 0.5          # the row's outline is walked at this spacing for the ROAD check (a long wall has no vertex mid-span)


def measured_rows(proj: Path):
    """(rows, problems, every blocks group is measured and nothing else is stood). The rows are the ones DERIVED from each
    measured group's pinned authority tables (massing.expected_rows); the rows file is compared with them (compare_rows)
    and every difference is a problem. Where the authority itself cannot be read, the file's own checked rows are returned
    so the report still shows them, and the problems fail the gate."""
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
        raw = json.loads((proj / g["file"]).read_text(encoding="utf-8"))
        expected, why_a = massing.expected_rows(proj, g["authority"])
        bad += [f"{g['file']}: {w}" for w in why_a]
        if not why_a:
            bad += [f"{g['file']}: {w}" for w in massing.compare_rows(raw, expected)]
            mine = [dict(r) for r in expected]
        else:
            mine = []
            for b in raw if isinstance(raw, list) else []:
                why, row = massing.check_row(b)
                if why:
                    bad.append(why)
                else:
                    mine.append(dict(row, building=b.get("building")))
        bad += [f"{g['file']}: {w}" for w in massing.stale_acceptances(mine, g)]
        acc = massing.accepted(g)
        tri = g.get("collider_tri_m", massing.COLLIDER_TRI_M)
        for row in mine:
            row["_hold"] = massing.hold_of(row)
            row["_accepted"] = acc.get(row["key"]) if row["_hold"] else None
            row["_collider_tri_m"] = float(tri) if isinstance(tri, (int, float)) and not isinstance(tri, bool) else massing.COLLIDER_TRI_M
        rows += mine
    only = bool(groups) and all(massing.is_measured(g) for g in groups) and not spec.get("buildings")
    return rows, bad, only


def read_obj(path: Path):
    """(vertices, {kind: [faces]}) for the four kinds of mesh the gate reads"""
    V, faces = [], {"roof": [], "wall": [], "road": [], "kerb": [], "grass": [], "collider": [], "shell": []}
    cur = also = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            c = line[:2]
            if c == "v ":
                p = line.split()
                V.append((float(p[1]), float(p[2]), float(p[3])))
            elif c == "f ":
                if cur is not None:
                    fc = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                    cur.append(fc)
                    if also is not None:
                        also.append(fc)
            elif c in ("o ", "g "):
                u = line[2:].strip().upper()
                cur = (faces["roof"] if u.startswith(ROOF) else faces["wall"] if u.startswith(WALLS)
                       else faces["road"] if u.startswith(ROADS) else faces["kerb"] if u.startswith(KERBS)
                       else faces["grass"] if u.startswith(GRASS) else None)
                # a wall face is also kept by what it is: the collider (1WALL_TILTUP*) or the visible shell
                also = faces["collider"] if u.startswith(COLLIDER) else faces["shell"] if u.startswith(SHELL) else None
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


class GroundUnder(Under):
    """the built ground under (x, z): the highest triangle's height and its longest edge in 3-D"""

    def edge(self, x, z):
        best = None
        for a, b, c in self.b.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))), ()):
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-12:
                continue
            l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            l3 = 1.0 - l1 - l2
            if l1 < -1e-9 or l2 < -1e-9 or l3 < -1e-9:
                continue
            y = l1 * a[1] + l2 * b[1] + l3 * c[1]
            if best is None or y > best[0]:
                best = (y, max(math.dist(a, b), math.dist(b, c), math.dist(c, a)))
        return best


class LevelEdges:
    """the level edges of a set of faces (a wall's top and bottom runs, a collider skirt's top), bucketed: how much of an
    outline stands under one at a given height"""

    def __init__(self, V, faces, boxes):
        self.b = {}
        seen = set()
        for fc in faces:
            n = len(fc)
            for k in range(n):
                p, q = V[fc[k]], V[fc[(k + 1) % n]]
                if abs(p[1] - q[1]) > LEVEL_M or (abs(p[0] - q[0]) < 1e-6 and abs(p[2] - q[2]) < 1e-6):
                    continue
                e = tuple(sorted(((round(p[0], 3), round(p[2], 3)), (round(q[0], 3), round(q[2], 3))))) + (round(p[1], 2),)
                if e in seen:
                    continue
                seen.add(e)
                x0, x1, z0, z1 = min(p[0], q[0]), max(p[0], q[0]), min(p[2], q[2]), max(p[2], q[2])
                if not any(x1 >= b[0] and x0 <= b[1] and z1 >= b[2] and z0 <= b[3] for b in boxes):
                    continue
                seg = (p[0], p[2], q[0], q[2], (p[1] + q[1]) / 2)
                for i in range(int(math.floor((x0 - EDGE_TOL_M) / CELL)), int(math.floor((x1 + EDGE_TOL_M) / CELL)) + 1):
                    for j in range(int(math.floor((z0 - EDGE_TOL_M) / CELL)), int(math.floor((z1 + EDGE_TOL_M) / CELL)) + 1):
                        self.b.setdefault((i, j), []).append(seg)

    def cover(self, ring, y):
        """the share of a ring, walked every WALK_M, within EDGE_TOL_M of a level edge at height y (within ROOF_TOL_M)"""
        pts = []
        for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / WALK_M))
            pts += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n)]
        hit = 0
        for x, z in pts:
            for ax, az, bx, bz, ey in self.b.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))), ()):
                if abs(ey - y) > ROOF_TOL_M:
                    continue
                dx, dz = bx - ax, bz - az
                u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
                if math.hypot(x - (ax + u * dx), z - (az + u * dz)) <= EDGE_TOL_M:
                    hit += 1
                    break
        return hit / len(pts) if pts else 0.0


class TopEdges:
    """every edge of a set of faces that is not vertical, with its two end heights, bucketed: how much of an outline
    stands under a wall edge whose height THERE is the one asked for. The top run of a wall under a measured pitched roof
    is not level, so LevelEdges cannot read it (2026-12-03, tools/measured_roofs.py)"""

    def __init__(self, V, faces, boxes):
        self.b = {}
        seen = set()
        for fc in faces:
            n = len(fc)
            for k in range(n):
                p, q = V[fc[k]], V[fc[(k + 1) % n]]
                if abs(p[0] - q[0]) < 1e-6 and abs(p[2] - q[2]) < 1e-6:
                    continue
                e = tuple(sorted(((round(p[0], 3), round(p[2], 3), round(p[1], 2)), (round(q[0], 3), round(q[2], 3), round(q[1], 2)))))
                if e in seen:
                    continue
                seen.add(e)
                x0, x1, z0, z1 = min(p[0], q[0]), max(p[0], q[0]), min(p[2], q[2]), max(p[2], q[2])
                if not any(x1 >= b[0] and x0 <= b[1] and z1 >= b[2] and z0 <= b[3] for b in boxes):
                    continue
                seg = (p[0], p[2], p[1], q[0], q[2], q[1])
                for i in range(int(math.floor((x0 - EDGE_TOL_M) / CELL)), int(math.floor((x1 + EDGE_TOL_M) / CELL)) + 1):
                    for j in range(int(math.floor((z0 - EDGE_TOL_M) / CELL)), int(math.floor((z1 + EDGE_TOL_M) / CELL)) + 1):
                        self.b.setdefault((i, j), []).append(seg)

    def cover(self, ring, at):
        """the share of a ring, walked every WALK_M, within EDGE_TOL_M of an edge whose height at the nearest point is
        within ROOF_TOL_M of at(x, z)"""
        pts = []
        for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / WALK_M))
            pts += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n)]
        hit = 0
        for x, z in pts:
            y = at(x, z)
            for ax, az, ay, bx, bz, by in self.b.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))), ()):
                dx, dz = bx - ax, bz - az
                u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
                if math.hypot(x - (ax + u * dx), z - (az + u * dz)) <= EDGE_TOL_M and abs(ay + u * (by - ay) - y) <= ROOF_TOL_M:
                    hit += 1
                    break
        return hit / len(pts) if pts else 0.0


class Slices:
    """the triangles of a wall or a collider, bucketed in plan: is the mesh THERE at a point of an outline, at a height?
    A triangle the horizontal plane at that height cuts gives a segment in plan; the point is on the mesh when it lies
    within EDGE_TOL_M of one."""

    def __init__(self, V, faces, boxes):
        self.b = {}
        for fc in faces:
            for k in range(1, len(fc) - 1):
                t = (V[fc[0]], V[fc[k]], V[fc[k + 1]])
                x0, x1 = min(p[0] for p in t), max(p[0] for p in t)
                z0, z1 = min(p[2] for p in t), max(p[2] for p in t)
                if not any(x1 >= b[0] and x0 <= b[1] and z1 >= b[2] and z0 <= b[3] for b in boxes):
                    continue
                item = (t, min(p[1] for p in t), max(p[1] for p in t))
                for i in range(int(math.floor((x0 - EDGE_TOL_M) / CELL)), int(math.floor((x1 + EDGE_TOL_M) / CELL)) + 1):
                    for j in range(int(math.floor((z0 - EDGE_TOL_M) / CELL)), int(math.floor((z1 + EDGE_TOL_M) / CELL)) + 1):
                        self.b.setdefault((i, j), []).append(item)

    def at(self, x, z, y, tol=EDGE_TOL_M):
        for t, y0, y1 in self.b.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))), ()):
            if y < y0 or y > y1:
                continue
            cut = []                                       # where the plane at y crosses the triangle's edges, in plan
            for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                if (p[1] - y) * (q[1] - y) <= 0.0 and abs(p[1] - q[1]) > 1e-12:
                    u = (y - p[1]) / (q[1] - p[1])
                    cut.append((p[0] + u * (q[0] - p[0]), p[2] + u * (q[2] - p[2])))
                elif abs(p[1] - y) <= 1e-12 and abs(q[1] - y) <= 1e-12:
                    cut += [(p[0], p[2]), (q[0], q[2])]    # an edge lying in the plane
            for (ax, az), (bx, bz) in zip(cut, cut[1:]):
                dx, dz = bx - ax, bz - az
                dd = dx * dx + dz * dz
                u = 0.0 if dd < 1e-18 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / dd))
                if math.hypot(x - (ax + u * dx), z - (az + u * dz)) <= tol:
                    return True
        return False

    def gaps(self, ring, fine, grounds):
        """the runs of consecutive outline at which the mesh is missing at car height, longest first. ``fine`` is
        face_samples(ring, GAP_STEP_M) and ``grounds`` the built ground under each. A sample is missing when the mesh is
        not within GAP_TOL_M of it at its ground + a height of CAR_HEIGHTS_M; a sample with no ground is not judged and
        ends a run. Runs go round the outline, so one may turn a corner; it is given to the face that holds most of it:
        {"length_m", "height_m", "face", "face_m", "from_m", "to_m", "centre_en", "faces", "outline_m"}"""
        out, n = [], len(fine)
        outline = round(sum(ln for _f, _d, ln, _x, _z in fine), 3)
        for h in CAR_HEIGHTS_M:
            miss = [g is not None and not self.at(x, z, g[0] + h, GAP_TOL_M) for (_f, _d, _l, x, z), g in zip(fine, grounds)]
            if not any(miss):
                continue
            start = 0 if all(miss) else next(k for k in range(n) if miss[k] and not miss[k - 1])
            k = 0
            while k < n:
                i = (start + k) % n
                if not miss[i]:
                    k += 1
                    continue
                run = []
                while k < n and miss[(start + k) % n]:
                    run.append(fine[(start + k) % n])
                    k += 1
                per = {}
                for f, d, ln, _x, _z in run:
                    per.setdefault(f, []).append((d, ln))
                face = max(per, key=lambda f: sum(ln for _d, ln in per[f]))
                a = min(d - ln / 2 for d, ln in per[face])
                b = max(d + ln / 2 for d, ln in per[face])
                (x0, z0), (x1, z1) = ring[face], ring[(face + 1) % len(ring)]
                fm = math.hypot(x1 - x0, z1 - z0)
                u = (a + b) / 2 / fm if fm else 0.0
                out.append({"length_m": round(sum(ln for _f, _d, ln, _x, _z in run), 3), "height_m": h, "face": face,
                            "face_m": round(fm, 2), "from_m": round(a, 2), "to_m": round(b, 2),
                            "centre_en": [round(x0 + u * (x1 - x0), 2), round(z0 + u * (z1 - z0), 2)], "faces": sorted(per),
                            "outline_m": outline})
        return sorted(out, key=lambda r: -r["length_m"])

    def cover(self, samples, grounds):
        """per height of CAR_HEIGHTS_M: (samples where the mesh is there at ground + that height, samples judged). A
        sample with no built ground under it is not judged here"""
        out = []
        for h in CAR_HEIGHTS_M:
            judged = [(x, z, g[0]) for (x, z), g in zip(samples, grounds) if g is not None]
            out.append((sum(1 for x, z, gy in judged if self.at(x, z, gy + h)), len(judged)))
        return out


def face_samples(ring, step):
    """every face of an outline walked on its own, in equal parts no longer than ``step``: [(face, the distance along
    the face of the part's middle, the part's length, x, z)]. A run of these is a length of outline, in metres"""
    out = []
    for f, ((x0, z0), (x1, z1)) in enumerate(zip(ring, ring[1:] + ring[:1])):
        length = math.hypot(x1 - x0, z1 - z0)
        if length <= 0.0:
            continue
        n = max(1, int(math.ceil(length / step - 1e-9)))
        for k in range(n):
            u = (k + 0.5) / n
            out.append((f, u * length, length / n, x0 + (x1 - x0) * u, z0 + (z1 - z0) * u))
    return out


def gap_said(key, what, g):
    """a run of missing mesh, said: the building, the face, the run's length and where it is"""
    head = f"the {what} of {key} is missing at car height (ground + {g['height_m']:g} m) along "
    tail = f" (the longest run allowed is {GAP_MAX_M:g} m)"
    if g["length_m"] >= g["outline_m"] - 1e-6:             # nothing of it is there: no face and no place to name
        return head + f"the whole of its outline, all {len(g['faces'])} faces, {g['length_m']:.2f} m" + tail
    turn = [f for f in g["faces"] if f != g["face"]]
    more = ("" if not turn else f", and round the corner onto face {', '.join(str(f) for f in turn)}" if len(turn) <= 3
            else f", and round the corners onto {len(turn)} more faces")
    return (head + f"{g['length_m']:.2f} m of its outline: face {g['face']} ({g['face_m']:.2f} m long), from {g['from_m']:.2f} m to "
            f"{g['to_m']:.2f} m along it{more}, centred at E {g['centre_en'][0]:.2f}, N {g['centre_en'][1]:.2f}" + tail)


def lap_points(proj: Path):
    """the lap's centre line in plan (data/centerline.local.json): what a collider's need is measured from"""
    return [(p[0], p[2]) for p in json.loads((proj / "data" / "centerline.local.json").read_text(encoding="utf-8")).get("points_xyz_m", [])]


def run(proj: Path, obj: Path | None = None):
    rows, bad, only = measured_rows(proj)
    rep = {"obj": str(obj or proj / "data" / "track.obj"), "measured_rows": len(rows), "refused_rows": bad,
           "limits": {"IOU_MIN": IOU_MIN, "ROOF_TOL_M": ROOF_TOL_M, "FLAT_M": FLAT_M, "SCAN_M": SCAN_M,
                      "MAX_ON_ROAD": MAX_ON_ROAD, "MAX_ON_KERB": MAX_ON_KERB, "EDGE_TOL_M": EDGE_TOL_M,
                      "WALL_COVER_MIN": WALL_COVER_MIN, "COLLIDER_REQUIRED_M": COLLIDER_REQUIRED_M,
                      "HELD_BUILT_IOU": HELD_BUILT_IOU, "CAR_HEIGHTS_M": list(CAR_HEIGHTS_M), "GAP_MAX_M": GAP_MAX_M,
                      "GAP_STEP_M": GAP_STEP_M, "GAP_TOL_M": GAP_TOL_M}}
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
               "roof_form": r["roof_form"], "hold": r["_hold"], "hold_accepted_because": r["_accepted"],
               "frame": r.get("frame"),
               "_collider_tri_m": r.get("_collider_tri_m", massing.COLLIDER_TRI_M)}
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
            fitted, ground_z = roofs.height_fn(r, xy), want - r["wall_h_m"]
            row["_roof_at"] = lambda x, z, _f=fitted, _g=ground_z: _g + _f(x, z)      # its walls rise to the fitted roof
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
    # each built row's own walls and its own collider, round its own outline at its roof level
    shell, coll, lap = LevelEdges(V, faces["shell"], boxes), LevelEdges(V, faces["collider"], boxes), lap_points(proj)
    ground = GroundUnder(V, faces["grass"] + faces["road"] + faces["kerb"], boxes)
    top_shell = None                                       # built only where a pitched row is judged
    shell_at, coll_at = Slices(V, faces["shell"], boxes), Slices(V, faces["collider"], boxes)
    share = lambda hit_n: [round(h / n, 4) if n else None for h, n in hit_n]
    said = lambda hit_n: ", ".join(f"at ground + {h:g} m on {a} of {n} samples" for h, (a, n) in zip(CAR_HEIGHTS_M, hit_n))
    for row in out:
        if row.get("_skip_walls") or row.get("roof_z_built") is None:
            continue
        ring = row["_ring"]
        near = min((math.hypot(x - lx, z - lz) for x, z in ring for lx, lz in lap), default=None)
        roof_at = row.pop("_roof_at", None)
        if roof_at is not None:
            # a measured pitched roof: the walls' top run follows the fitted planes (read with its own height at each point);
            # the collider is the author's, level at the eave, round each planar part
            if top_shell is None:
                top_shell = TopEdges(V, faces["shell"], boxes)
            w, c = top_shell.cover(ring, roof_at), coll.cover(ring, row["roof_z_built"])
        else:
            w, c = shell.cover(ring, row["roof_z_built"]), coll.cover(ring, row["roof_z_built"])
        need = near is not None and near <= COLLIDER_REQUIRED_M
        row.update({"walls_cover": round(w, 4), "collider_cover": round(c, 4), "lap_m": None if near is None else round(near, 1),
                    "collider_required": need})
        why = []
        if w < WALL_COVER_MIN:
            why.append(f"its walls stand round {w:.0%} of its outline (< {WALL_COVER_MIN:.0%})")
        if need and c < WALL_COVER_MIN:
            why.append(f"its collider stands round {c:.0%} of its outline (< {WALL_COVER_MIN:.0%}), {near:.1f} m from the lap: "
                       "a car would drive through it")
        samples = massing.arc_samples(ring, WALK_M)
        got = [ground.edge(x, z) for x, z in samples]
        # the visible walls just above their own ground, wherever there is built ground under the outline (a far block
        # past the built ground is not judged): a wall that floats, or lacks a band on one face, shows
        w_at = shell_at.cover(samples, got)
        row.update({"walls_at_car_height": share(w_at), "walls_car_hits": [list(v) for v in w_at]})
        if w_at[0][1] and any(a < WALL_COVER_MIN * n for a, n in w_at):
            why.append(f"its walls are there {said(w_at)} of its outline (< {WALL_COVER_MIN:.0%}): the wall floats over its "
                       "ground or has a gap at car height")
        # NO OPENING: the longest run of outline each mesh is missing from at car height, every face walked finely
        fine = face_samples(ring, GAP_STEP_M)
        fine_g = [ground.edge(x, z) for _f, _d, _l, x, z in fine]
        w_gaps = shell_at.gaps(ring, fine, fine_g)
        row.update({"walls_gap_max_m": w_gaps[0]["length_m"] if w_gaps else 0.0, "walls_gaps": w_gaps[:GAPS_LISTED]})
        if w_gaps and w_gaps[0]["length_m"] > GAP_MAX_M + 1e-9:
            why.append(gap_said(row["key"], "wall", w_gaps[0]) + ": an opening in the wall, where measured massing has none")
        if need or c > 0.0:
            c_gaps = coll_at.gaps(ring, fine, fine_g)
            row.update({"collider_gap_max_m": c_gaps[0]["length_m"] if c_gaps else 0.0, "collider_gaps": c_gaps[:GAPS_LISTED]})
            if c_gaps and c_gaps[0]["length_m"] > GAP_MAX_M + 1e-9:
                why.append(gap_said(row["key"], "collider", c_gaps[0]) + ": a car could enter the building there")
        if need or c > 0.0:
            # ... and the collider's ACTUAL triangles the same way: at the roof level and over ground is not enough, it
            # must be there where a car is
            c_at = coll_at.cover(samples, got)
            row.update({"collider_at_car_height": share(c_at), "collider_car_hits": [list(v) for v in c_at]})
            if c_at[0][1] and any(a < WALL_COVER_MIN * n for a, n in c_at):
                why.append(f"its collider is there {said(c_at)} of its outline (< {WALL_COVER_MIN:.0%}): a car would pass "
                           "under or through it")
        if c > 0.0:
            # the ground its collider stands on, read off the artifact: every sample over ground, none over a triangle
            # coarser than the group's collider_tri_m (the gate's own drive_test reads a wall over coarser ground as floating)
            none, edges, limit = sum(1 for g in got if g is None), [g[1] for g in got if g is not None], row["_collider_tri_m"]
            over = sum(1 for e in edges if e > limit + 1e-6)
            row.update({"collider_samples": len(got), "collider_no_ground": none, "collider_ground_edge_max_m": round(max(edges), 3) if edges else None,
                        "collider_ground_over_8m": sum(1 for e in edges if e > massing.COLLIDER_TRI_M), "collider_tri_m": limit})
            if none:
                why.append(f"its collider has no built ground under {none} of {len(got)} samples of its outline")
            if over:
                why.append(f"its collider stands over ground triangles up to {max(edges):.3f} m long at {over} of {len(got)} samples, "
                           f"past the group's collider_tri_m {limit:g} m")
        if why:
            row["why"] = "; ".join(filter(None, [row.get("why")] + why))
    # the walls inside each row's outline, against the built road and kerb under them
    road, kerb = Under(V, faces["road"], boxes), Under(V, faces["kerb"], boxes)
    wall_pts = {(round(V[i][0], WELD), round(V[i][2], WELD)) for fc in faces["wall"] for i in fc}
    on_road = on_kerb = judged = 0
    for row, box in zip(out, boxes):
        row.pop("_collider_tri_m", None)
        row.pop("_roof_at", None)                          # a pitched row with no roof on its planes never reached its walls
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
        "frames": {s: sum(1 for r in out if (r.get("frame") or {}).get("served_as") == s)
                   for s in sorted({str((r.get("frame") or {}).get("served_as")) for r in out})},
        "walls_cover_min": min((r["walls_cover"] for r in out if "walls_cover" in r), default=None),
        "collider_cover_min": min((r["collider_cover"] for r in out if r.get("collider_required")), default=None),
        "colliders_required": sum(1 for r in out if r.get("collider_required")),
        "collider_samples": sum(r.get("collider_samples", 0) for r in out),
        "collider_gap_max_m": max((r["collider_gap_max_m"] for r in out if "collider_gap_max_m" in r), default=None),
        "walls_gap_max_m": max((r["walls_gap_max_m"] for r in out if "walls_gap_max_m" in r), default=None),
        "collider_car_cover_min": [min((r["collider_at_car_height"][k] for r in out if r.get("collider_at_car_height")
                                        and r["collider_at_car_height"][k] is not None), default=None) for k in range(len(CAR_HEIGHTS_M))],
        "walls_car_cover_min": [min((r["walls_at_car_height"][k] for r in out if r.get("walls_at_car_height")
                                     and r["walls_at_car_height"][k] is not None), default=None) for k in range(len(CAR_HEIGHTS_M))],
        "collider_no_ground": sum(r.get("collider_no_ground", 0) for r in out),
        "collider_ground_over_8m": sum(r.get("collider_ground_over_8m", 0) for r in out),
        "collider_ground_edge_max_m": max((r["collider_ground_edge_max_m"] for r in out if r.get("collider_ground_edge_max_m") is not None), default=None),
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
            print(f"[buildings] REFUSED: {w}")
        for r in rep["rows"]:
            if r.get("held_not_built"):
                print(f"[buildings] {r['key']}: HELD, not built (as it should be): {r['hold']}")
                continue
            if r.get("hold") and r.get("hold_accepted_because"):
                print(f"[buildings] {r['key']}: held ({r['hold']}); built because the config accepts it: {r['hold_accepted_because']}")
            err = "-" if r["roof_err_m"] is None else f"{r['roof_err_m']:+.3f}"
            car = lambda k: "not judged" if not r.get(k) else " / ".join(f"{a} of {n}" for a, n in r[k])
            cov = ("" if "walls_cover" not in r else
                   f"; walls round {r['walls_cover']:.0%} of its outline, collider round {r['collider_cover']:.0%} "
                   f"({'required' if r['collider_required'] else 'not required'}, {r['lap_m']} m from the lap); at ground + "
                   f"{' / '.join(f'{h:g}' for h in CAR_HEIGHTS_M)} m the collider is there on {car('collider_car_hits')} samples, "
                   f"the walls on {car('walls_car_hits')}; longest run missing there: collider "
                   f"{r.get('collider_gap_max_m', 'not judged')} m, walls {r.get('walls_gap_max_m', 'not judged')} m")
            print(f"[buildings] {r['key']} (building {r['building']}): {r['area_m2']} m2, wall {r['wall_h_m']} m; IoU {r['iou']:.4f}; "
                  f"roof {err} m off its measured elevation{cov}; {r['wall_points']} wall points, {r['on_road']} on the road, "
                  f"{r['on_kerb']} on a kerb" + (f"  <-- {r['why']}" if r.get("why") else ""))
        print(f"[buildings] {rep['measured_rows']} measured row(s): {rep['held_not_built']} held and not built, "
              f"{rep['held_accepted']} held and accepted by the config; {rep['failed_rows']} failed; IoU min {rep['iou_min']} "
              f"(floor {IOU_MIN}); roof error {rep['roof_err_m']['min']} .. {rep['roof_err_m']['max']} m (within {ROOF_TOL_M}); "
              f"walls round at least {rep['walls_cover_min']} of each outline, {rep['colliders_required']} required collider(s) round "
              f"at least {rep['collider_cover_min']} (floor {WALL_COVER_MIN}); under the colliders {rep['collider_samples']} samples, "
              f"{rep['collider_no_ground']} with no ground, {rep['collider_ground_over_8m']} over triangles past "
              f"{massing.COLLIDER_TRI_M:g} m, the longest edge {rep['collider_ground_edge_max_m']} m; at ground + "
              f"{' / '.join(f'{h:g}' for h in CAR_HEIGHTS_M)} m the colliders are there on at least "
              f"{' / '.join(str(v) for v in rep['collider_car_cover_min'])} of each outline's samples and the walls on at least "
              f"{' / '.join(str(v) for v in rep['walls_car_cover_min'])}; the longest run of outline missing at car height: "
              f"collider {rep['collider_gap_max_m']} m, walls {rep['walls_gap_max_m']} m (at most {GAP_MAX_M:g}); "
              f"{rep['on_road']} wall point(s) on the road, {rep['on_kerb']} on a kerb, of {rep['wall_points_judged']}; "
              f"{rep['extra_roofs']} built roof(s) no row accounts for ({'gated' if rep['extra_roofs_gated'] else 'counted, not gated'}); "
              f"footprints served as: {', '.join(f'{n} {s}' for s, n in rep['frames'].items())}")
        print(f"[buildings] {rep['verdict']}")
    if out:
        out.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 0 if rep["verdict"] in ("PASS", "NOT ASKED") else 1


if __name__ == "__main__":
    sys.exit(main())
