"""Measured PITCHED roofs for measured massing (opt-in, by a row; first written for Denver Grand Prix, 2026-12-03).

tools/measured_massing.py stands a row flat and holds every roof that was not measured flat. This module lets a measured
row carry a roof that WAS measured pitched: the planes tools/lidar_roof_forms.py fitted to the lidar's roof points, and
nothing the fit does not say. Two forms, the two the fit gives planes for that a ring can carry exactly:

    shed    one plane:   h = h_m + gx (x - x_ref) + gy (y - y_ref)
    gable   two planes:  h = ridge_m - pitch |b|, b the distance from the ridge line, which runs along the long (or,
                         "ridge_axis": "short", the short) axis of the footprint's oriented box, through its centre

A hip is not stood here (no measured hip has passed the rule of tracks/denver-grand-prix/source/buildings/
roof_forms_rule.md yet); a row that names one stays held, as any roof not measured flat does.

A pitched row is a measured-massing row (same keys, same refusals) whose ``roof_form`` is "shed" or "gable" and which
carries ``roof_fit``, the fit's own numbers:

    "roof_form": "gable", "roof_form_source": "...who measured it and how...",
    "roof_fit": {"ridge_axis": "long", "ridge_m": 6.53, "eave_m": 5.41, "pitch": 0.135,
                 "rms_m": 0.111, "kept": 0.978, "n_roof": 1243}
    "roof_form": "shed",
    "roof_fit": {"ref_lonlat": [lon, lat], "h_m": 8.5, "gx": 0.1, "gy": -0.19, "low_m": 7.9, "high_m": 9.1,
                 "rms_m": 0.107, "kept": 0.989, "n_roof": 271}

Every height in ``roof_fit`` is over the row's ``ground_navd88_m``, which for a pitched row is the lidar ground the fit
measured its heights over (the fitted table's ground_m), and the row's ``wall_h_m`` is the roof's lowest height over the
ring (the eave), so the row carries no second, contradicting height. check() refuses a row whose numbers disagree with
each other; whether they are the FITTED numbers, and whether that fit may be built, is the gate's question
(tools/building_gate.py joins the row to the pinned tables). A row that names "shed" or "gable" WITHOUT roof_fit is not
refused: it is simply not flat, and stays held.

How it stands, in the author's own terms and with no new placement code: each plane is a part of the SOURCE ring (a gable's
ring cut along its ridge line) stood as the author's ledger-0083 pass-4 "shed" row, whose walls rise to the plane at every
ring vertex and whose roof is the ring on it. So the built roof covers the source's own polygon, not its box, and a gable's
end walls rise to the ridge. A flat stand-in for a pitched row is what the gate fails.

Pure Python (no bpy, no numpy), as tools/measured_massing.py.
"""
from __future__ import annotations

import math

PITCHED = ("shed", "gable")
RECT_FILL = 0.82          # tools/lidar_roof_forms.py RECT_FILL (the author's): a gable is fitted only on a ring filling its box
MIN_RISE_M = 0.3          # tools/lidar_roof_forms.py MIN_RISE_M: a roof rising less than this over its ring is flat
PITCH_MAX = 4.0           # a gradient past this (76 degrees) is a wall or a unit error, not a roof
CONSISTENT_M = 0.06       # the row's own numbers agree within this (they are the fit's, rounded to 0.01 m and 0.001)
FIT_KEYS = {"shed": ("ref_lonlat", "h_m", "gx", "gy", "low_m", "high_m", "rms_m", "kept", "n_roof"),
            "gable": ("ridge_axis", "ridge_m", "eave_m", "pitch", "rms_m", "kept", "n_roof")}
PART_MIN_M2 = 0.5         # a gable half smaller than this is a ring that does not straddle its ridge: refused
PLANE_TOL_M = 0.05        # [invented] the gate: a built roof vertex this far off the fitted plane is not on it (the built roof IS
                          # the planes; the exporter welds to 1 cm)
LEVEL_M = 0.02            # tools/building_gate.py FLAT_M: a built roof whose vertices are within this of each other is level
STAND_IN_IOU = 0.5        # [invented] a level roof over this share of a pitched row's outline is a flat stand-in for it
GRID_N = 15               # the gate: every built roof triangle is sampled on a barycentric grid of this many subdivisions,
                          # (GRID_N + 1)(GRID_N + 2) / 2 = 136 points: its corners, its edges and its interior. PLAYBOX
                          # Codex's control (2026-12-03) read a sagging gable at this density; taken as given


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_pitched(row):
    """True when a row (raw or checked) names a pitched form this module stands AND carries its fitted planes. A row that
    only names the form ("gable", from whoever measured it) and has no roof_fit is not pitched here: it stays held, as any
    roof not measured flat does (tools/measured_massing.hold_of)"""
    return isinstance(row, dict) and row.get("roof_form") in PITCHED and isinstance(row.get("roof_fit"), dict)


def oriented_box(ring):
    """tools/lidar_roof_forms.py obox (the author's oriented_box), in pure Python: (centre, u the long axis, v the short,
    half long, half short, fill). The fit's a / b coordinates are along this u / v, so a gable's ridge line is this box's."""
    n = len(ring)
    area = abs(sum(ring[i][0] * ring[(i + 1) % n][1] - ring[(i + 1) % n][0] * ring[i][1] for i in range(n))) / 2
    best = None
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ex, ey)
        if ln < 1e-6:
            continue
        ux, uy = ex / ln, ey / ln
        vx, vy = -uy, ux
        us = [p[0] * ux + p[1] * uy for p in ring]
        vs = [p[0] * vx + p[1] * vy for p in ring]
        w, h = max(us) - min(us), max(vs) - min(vs)
        if best is None or w * h < best[0]:
            cu, cv = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
            best = (w * h, (cu * ux + cv * vx, cu * uy + cv * vy), (ux, uy), (vx, vy), w / 2, h / 2)
    if best is None:
        return None
    _, c, u, v, hw, hh = best
    if hw < hh:
        u, v, hw, hh = v, (-u[0], -u[1]), hh, hw
    return c, u, v, hw, hh, area / max(1e-9, 4 * hw * hh)


def _ring_xy(row, to_xy):
    ring = [to_xy(p) for p in row["footprint_lonlat"]]
    if len(ring) > 1 and ring[0] == ring[-1]:
        ring = ring[:-1]
    return ring


def _gable_frame(ring, fit):
    """(centre, the ridge's direction, the across-ridge direction, half width across the ridge, fill) of a gable row"""
    box = oriented_box(ring)
    if box is None:
        return None
    c, u, v, hw, hh, fill = box
    if fit["ridge_axis"] == "short":
        return c, v, (-u[0], -u[1]), hw, fill
    return c, u, v, hh, fill


def height_fn(row, to_xy):
    """the fitted roof of a CHECKED pitched row as a function (x, y) -> metres over its ground"""
    fit = row["roof_fit"]
    if row["roof_form"] == "shed":
        rx, ry = to_xy(fit["ref_lonlat"])
        h0, gx, gy = float(fit["h_m"]), float(fit["gx"]), float(fit["gy"])
        return lambda x, y: h0 + gx * (x - rx) + gy * (y - ry)
    c, _along, across, _half, _fill = _gable_frame(_ring_xy(row, to_xy), fit)
    r, s = float(fit["ridge_m"]), float(fit["pitch"])
    return lambda x, y: r - s * abs((x - c[0]) * across[0] + (y - c[1]) * across[1])


def check(row, to_xy):
    """refusal (a string) or None for the roof of a row tools/measured_massing.check_row has passed. ``to_xy`` is the
    origin's lon / lat -> metres (measured_massing.to_xy). Strict: a wrong type is refused, never converted."""
    key, form, fit = row["key"], row.get("roof_form"), row.get("roof_fit")
    if "roof_fit" not in row:
        return None                     # flat, or a form named without its planes: measured_massing holds whatever is not flat
    if form not in PITCHED:
        return f"block {key}: roof_fit is the fitted planes of a shed or a gable, but its roof_form is {form!r}"
    if not isinstance(fit, dict):
        return f"block {key}: roof_fit {fit!r} is not the fit's record (an object); leave the key out where no planes were fitted"
    want = FIT_KEYS[form]
    extra = sorted(k for k in fit if k not in want and not str(k).startswith("_"))
    missing = [k for k in want if k not in fit]
    if extra or missing:
        return (f"block {key}: roof_fit of a {form} carries exactly {', '.join(want)}"
                + (f"; missing {', '.join(missing)}" if missing else "") + (f"; not {', '.join(extra)}" if extra else ""))
    for k in ("rms_m", "kept"):
        if not _number(fit[k]) or fit[k] < 0:
            return f"block {key}: roof_fit.{k} {fit[k]!r} is not the fit's residual / kept share (a number, 0 or more)"
    if fit["kept"] > 1.0:
        return f"block {key}: roof_fit.kept {fit['kept']!r} is a share (at most 1)"
    if isinstance(fit["n_roof"], bool) or not isinstance(fit["n_roof"], int) or fit["n_roof"] < 1:
        return f"block {key}: roof_fit.n_roof {fit['n_roof']!r} is not a count of roof points (a whole number, 1 or more)"
    ring = _ring_xy(row, to_xy)
    wall = float(row["wall_h_m"])
    if form == "shed":
        p = fit["ref_lonlat"]
        if (not isinstance(p, (list, tuple)) or len(p) != 2 or not _number(p[0]) or not _number(p[1])
                or not -180.0 <= p[0] <= 180.0 or not -90.0 <= p[1] <= 90.0):
            return f"block {key}: roof_fit.ref_lonlat {p!r} is not [lon, lat] in degrees"
        for k in ("h_m", "gx", "gy", "low_m", "high_m"):
            if not _number(fit[k]):
                return f"block {key}: roof_fit.{k} {fit[k]!r} is not a number"
        if math.hypot(fit["gx"], fit["gy"]) > PITCH_MAX:
            return f"block {key}: roof_fit gradient {math.hypot(fit['gx'], fit['gy']):.2f} is not a roof's (over {PITCH_MAX:g})"
        h = height_fn(row, to_xy)
        hs = [h(x, y) for x, y in ring]
        lo, hi = min(hs), max(hs)
        if abs(lo - fit["low_m"]) > CONSISTENT_M or abs(hi - fit["high_m"]) > CONSISTENT_M:
            return (f"block {key}: roof_fit's plane runs {lo:.2f}..{hi:.2f} m over this ring, not the low_m / high_m it gives "
                    f"({fit['low_m']} / {fit['high_m']}): the plane and the footprint are not the same fit's")
    else:
        if fit["ridge_axis"] not in ("long", "short"):
            return f"block {key}: roof_fit.ridge_axis {fit['ridge_axis']!r} is \"long\" or \"short\" (the box axis the measured ridge runs along)"
        for k in ("ridge_m", "eave_m", "pitch"):
            if not _number(fit[k]):
                return f"block {key}: roof_fit.{k} {fit[k]!r} is not a number"
        if not 0.0 < fit["pitch"] <= PITCH_MAX:
            return f"block {key}: roof_fit.pitch {fit['pitch']!r} is not a roof's (over 0, at most {PITCH_MAX:g})"
        frame = _gable_frame(ring, fit)
        if frame is None:
            return f"block {key}: its footprint has no oriented box"
        _c, _along, _across, half, fill = frame
        if fill < RECT_FILL:
            return (f"block {key}: its ring fills {fill:.2f} of its box, under {RECT_FILL}: no gable is fitted to such a ring "
                    "(tools/lidar_roof_forms.py RECT_FILL)")
        if abs((fit["ridge_m"] - fit["pitch"] * half) - fit["eave_m"]) > CONSISTENT_M:
            return (f"block {key}: roof_fit ridge_m {fit['ridge_m']} - pitch {fit['pitch']} x {half:.2f} m is "
                    f"{fit['ridge_m'] - fit['pitch'] * half:.2f} m, not its eave_m {fit['eave_m']}: not one fit's numbers on this footprint")
        lo, hi = fit["eave_m"], fit["ridge_m"]
    if hi - lo < MIN_RISE_M:
        return f"block {key}: its fitted roof rises {hi - lo:.2f} m, under {MIN_RISE_M}: that is a flat roof, and is said as one"
    if lo <= 0.0:
        return f"block {key}: its fitted roof comes down to {lo:.2f} m over its ground: not a roof over walls"
    if abs(wall - lo) > CONSISTENT_M:
        return (f"block {key}: wall_h_m {wall:g} is not the fitted roof's lowest height over the ring ({lo:.2f} m): a pitched "
                "row's walls stand to its eaves")
    return None


def _clip(poly, n, d):
    """the part of a ring with p . n >= d (Sutherland-Hodgman, one half plane)"""
    out = []
    m = len(poly)
    for i in range(m):
        a, b = poly[i], poly[(i + 1) % m]
        sa, sb = a[0] * n[0] + a[1] * n[1] - d, b[0] * n[0] + b[1] * n[1] - d
        if sa >= 0:
            out.append(a)
        if (sa >= 0) != (sb >= 0):
            t = sa / (sa - sb)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def _area(ring):
    return abs(0.5 * sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
                         for i in range(len(ring))))


def planes(row, to_xy, to_lonlat):
    """(why, None) or (None, [the planar parts of a CHECKED pitched row]): each {"ring": [(x, y)...], "ref_xy", "h_m", "gx",
    "gy", "low_m", "high_m"}, heights over the row's ground. A shed is one part, its own ring; a gable two, its ring cut
    along the ridge line."""
    fit = row["roof_fit"]
    ring = _ring_xy(row, to_xy)
    if row["roof_form"] == "shed":
        ref = to_xy(fit["ref_lonlat"])
        parts = [(ring, ref, float(fit["h_m"]), float(fit["gx"]), float(fit["gy"]))]
    else:
        c, _along, across, _half, _fill = _gable_frame(ring, fit)
        r, s = float(fit["ridge_m"]), float(fit["pitch"])
        d = c[0] * across[0] + c[1] * across[1]
        parts = []
        for sign in (1.0, -1.0):
            n = (sign * across[0], sign * across[1])
            part = _clip(ring, n, sign * d)
            if len(part) < 3 or _area(part) < PART_MIN_M2:
                return f"block {row['key']}: its ring does not straddle its measured ridge line (one side is under {PART_MIN_M2} m2)", None
            parts.append((part, c, r, -s * n[0], -s * n[1]))       # falling away from the ridge on this side
    out = []
    for part, ref, h0, gx, gy in parts:
        hs = [h0 + gx * (x - ref[0]) + gy * (y - ref[1]) for x, y in part]
        out.append({"ring": part, "ref_xy": (ref[0], ref[1]), "ref_lonlat": list(to_lonlat(ref)), "h_m": h0, "gx": gx, "gy": gy,
                    "low_m": min(hs), "high_m": max(hs)})
    return None, out


def author_rows(row, base, to_xy, to_lonlat):
    """(why, None) or (None, the author's rows for a CHECKED pitched row). ``base`` is the row as
    tools/measured_massing.author_row stands a flat one (key, footprint, skin, set_in, roof, source), less its form and
    heights; each part becomes one ledger-0083 "shed" row on it: walls to the plane at every ring vertex, the roof the ring
    on the plane. A shed keeps the row's key; a gable's halves are <key>.r0 and <key>.r1."""
    why, parts = planes(row, to_xy, to_lonlat)
    if why:
        return why, None
    out = []
    ground_z = base["roof_z_m"] - base["wall_h_m"]                  # the scene height of the row's ground
    for i, p in enumerate(parts):
        q = {k: v for k, v in base.items() if k not in ("form", "wall_h_m", "roof_z_m", "footprint_lonlat", "key")}
        low = max(p["low_m"], MIN_RISE_M)
        q.update(key=row["key"] if len(parts) == 1 else f"{row['key']}.r{i}",
                 footprint_lonlat=[list(to_lonlat(pt)) for pt in p["ring"]],
                 form="shed", wall_h_m=low, ridge_h_m=p["high_m"],
                 plane={"ref_lonlat": p["ref_lonlat"], "h_m": p["h_m"], "gx": p["gx"], "gy": p["gy"]},
                 roof_z_m=ground_z + low)
        out.append(q)
    return None, out


def surface_planes(row, to_xy):
    """the fitted roof of a CHECKED pitched row as its planes [(ref x, ref y, height there, gx, gy)], metres over its
    ground: a shed is one, a gable two that meet at the ridge. The fitted SURFACE is their lower envelope: at any point the
    roof is the plane that is lowest there (height_fn is the same surface)."""
    fit = row["roof_fit"]
    if row["roof_form"] == "shed":
        rx, ry = to_xy(fit["ref_lonlat"])
        return [(rx, ry, float(fit["h_m"]), float(fit["gx"]), float(fit["gy"]))]
    c, _along, across, _half, _fill = _gable_frame(_ring_xy(row, to_xy), fit)
    r, s = float(fit["ridge_m"]), float(fit["pitch"])
    return [(c[0], c[1], r, -s * sign * across[0], -s * sign * across[1]) for sign in (1.0, -1.0)]


def judge_surface(planes_, tris, ground_z, tol=PLANE_TOL_M, n=GRID_N):
    """every built roof triangle against a fitted roof given as its planes, whose surface is their LOWER envelope (a shed:
    one plane; a gable: two, meeting at the ridge; a hip: four, meeting at the ridge and the hips. None of these has a
    valley; a form with one would need its own surface). ``tris`` as judge_built takes them.

    A triangle is ON the roof only when BOTH hold:
      one plane    its three corners lie within ``tol`` of the SAME fitted plane (a corner on a ridge is on both its planes)
      all over it  that plane is the roof everywhere in the triangle, within ``tol`` of the envelope. Read two ways: on a
                   barycentric grid of ``n`` subdivisions ((n + 1)(n + 2) / 2 points: corners, edges, interior), which
                   gives the share of the surface that is off; and EXACTLY, at the corners of the pieces the fitted
                   ridge and hip lines cut the triangle into (the error is linear on each piece, so its extreme is at
                   one of those corners): the worst error does not depend on where a grid point happens to fall
    Vertices alone are not enough (2026-12-03, PLAYBOX Codex's control): a gable re-triangulated with every corner on the
    planes but diagonals across the ridge passed with a plane error of 0.000 and sagged 1.75 m inside.

    Returns {"on", "crossing", "off": [(triangle, corner error, (worst sample error, x, y))...], "samples", "samples_off",
    "worst": (error, x, y)}:
      crossing   every corner is on the roof, but they are on DIFFERENT planes, or the triangle lies in one plane and
                 runs past that plane's ridge or hip line: between its corners the surface is not the fitted roof
      off        a corner is on no fitted plane at all
    """
    def h(k, x, y):
        rx, ry, h0, gx, gy = planes_[k]
        return h0 + gx * (x - rx) + gy * (y - ry)
    ks = range(len(planes_))
    grid = [(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)]
    out = {"on": [], "crossing": [], "off": [], "samples": 0, "samples_off": 0, "worst": (0.0, None, None)}
    for t in tris:
        plan, ys = t[0], t[1]
        e = [[ys[v] - (ground_z + h(k, plan[v][0], plan[v][1])) for v in range(3)] for k in ks]
        one = [k for k in ks if all(abs(x) <= tol for x in e[k])]
        corners_on = all(any(abs(e[k][v]) <= tol for k in ks) for v in range(3))
        corner_err = max(abs(ys[v] - (ground_z + min(h(k, plan[v][0], plan[v][1]) for k in ks))) for v in range(3))
        worst, off_n = (0.0, plan[0][0], plan[0][1]), 0
        for a, b, c in grid:
            x = a * plan[0][0] + b * plan[1][0] + c * plan[2][0]
            y = a * plan[0][1] + b * plan[1][1] + c * plan[2][1]
            err = a * ys[0] + b * ys[1] + c * ys[2] - (ground_z + min(h(k, x, y) for k in ks))
            if abs(err) > tol:
                off_n += 1
            if abs(err) > abs(worst[0]):
                worst = (err, x, y)
        # ... and exactly: the triangle cut along the fitted ridge / hip lines; on the piece where plane k is the roof the
        # error is linear, so it peaks at a corner of that piece
        (x0, y0), (x1, y1), (x2, y2) = plan
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) > 1e-12:
            ga = ((ys[1] - ys[0]) * (y2 - y0) - (ys[2] - ys[0]) * (y1 - y0)) / det        # the built triangle's own plane
            gb = ((x1 - x0) * (ys[2] - ys[0]) - (x2 - x0) * (ys[1] - ys[0])) / det
            for k in ks:
                piece = list(plan)
                for j in ks:
                    if j == k or len(piece) < 3:
                        continue
                    nx, ny = planes_[j][3] - planes_[k][3], planes_[j][4] - planes_[k][4]
                    c0 = h(j, 0.0, 0.0) - h(k, 0.0, 0.0)                                  # plane j - plane k = c0 + n . p
                    if abs(nx) < 1e-12 and abs(ny) < 1e-12:
                        piece = piece if c0 >= 0 else []
                    else:
                        piece = _clip(piece, (nx, ny), -c0)
                for x, y in piece if len(piece) >= 3 else ():
                    err = ys[0] + ga * (x - x0) + gb * (y - y0) - (ground_z + h(k, x, y))
                    if abs(err) > abs(worst[0]) + 1e-9:
                        worst = (err, x, y)
        out["samples"] += len(grid)
        out["samples_off"] += off_n
        if abs(worst[0]) > abs(out["worst"][0]):
            out["worst"] = worst
        kind = "off" if not corners_on else "on" if one and abs(worst[0]) <= tol else "crossing"
        out[kind].append((t, corner_err, worst))
    return out


def judge_built(row, ring, tris, ground_z, to_xy, iou, iou_min):
    """the built roof over a CHECKED pitched row against its fitted planes, for tools/building_gate.py (which owns the
    reading of the built mesh). ``ring`` is the row's outline in the local frame; ``tris`` the built roof triangles whose
    centre lies inside it, each (its three plan corners [(x, z), ...], its three heights, its island id); ``ground_z`` the
    scene height of the row's ground; ``iou`` the gate's own scanline measure. Returns the row's numbers and ``why`` (None =
    it stands as fitted):

      on the planes   every counted triangle lies in ONE fitted plane, and that plane is the roof all over it: corners,
                      edges and interior on a barycentric grid of GRID_N subdivisions within PLANE_TOL_M (judge_surface).
                      A triangle whose corners sit on different planes, or that runs past a ridge, is named and fails
      footprint       the triangles on the planes against the row's own polygon, intersection over union >= iou_min
      ridge, eave     the highest and lowest built roof vertex against the fit's highest and lowest over the ring
      flat stand-in   a LEVEL roof over STAND_IN_IOU of the outline is said as that: a pitched roof stood flat fails
    """
    h = height_fn(row, to_xy)
    hs = [h(x, z) for x, z in ring]
    want_lo, want_hi = ground_z + min(hs), ground_z + max(hs)
    if row["roof_form"] == "gable":
        want_hi = ground_z + float(row["roof_fit"]["ridge_m"])
    # roof_z_* are the EAVE (the gate's own fields: its walls and collider are read at that height); ridge_z_* the top
    out = {"roof_form": row["roof_form"], "roof_z_want": round(want_lo, 3), "ridge_z_want": round(want_hi, 3), "iou": 0.0,
           "roof_z_built": None, "ridge_z_built": None, "roof_err_m": None, "roof_spread_m": None, "plane_err_m": None, "islands": [],
           "surface_err_m": None, "surface_err_at": None, "surface_samples": 0, "surface_samples_off": 0, "crossing_triangles": 0,
           "surface_grid_n": GRID_N}
    if not tris:
        out["why"] = "no built roof over its outline"
        return out
    judged = judge_surface(surface_planes(row, to_xy), tris, ground_z)
    on = [(t[0], t[1], t[2], corner_err) for t, corner_err, _w in judged["on"]]
    off_err = max((corner_err for _t, corner_err, _w in judged["off"]), default=0.0)
    level = [t[0] for t in tris if max(t[1]) - min(t[1]) <= LEVEL_M]
    w = judged["worst"]
    out.update(surface_err_m=round(abs(w[0]), 3), surface_err_at=None if w[1] is None else [round(w[1], 3), round(w[2], 3)],
               surface_samples=judged["samples"], surface_samples_off=judged["samples_off"], crossing_triangles=len(judged["crossing"]))
    why = []
    if judged["crossing"]:
        err, x, y = max((c[2] for c in judged["crossing"]), key=lambda c: abs(c[0]))
        why.append(f"{row['key']}: {len(judged['crossing'])} built roof triangle(s) do not lie in one fitted plane of its {row['roof_form']} "
                   f"(their corners sit on different planes, or one runs past its ridge line): at local E {x:.3f}, N {y:.3f} the built "
                   f"surface is {err:+.3f} m off the fitted roof inside a triangle, and {judged['samples_off'] / judged['samples']:.1%} of the "
                   f"{judged['samples']} points sampled on its roof triangles ({GRID_N} subdivisions each) are more than {PLANE_TOL_M} m off")
    if on:
        v = iou(ring, [t[0] for t in on])
        ys = [y for t in on for y in t[1]]
        lo, hi = min(ys), max(ys)
        out.update(iou=round(v, 4), roof_z_built=round(lo, 3), ridge_z_built=round(hi, 3), roof_err_m=round(max(lo - want_lo, hi - want_hi, key=abs), 3),
                   roof_spread_m=round(hi - lo, 3), plane_err_m=round(max(t[3] for t in on), 3), islands=sorted({t[2] for t in on}))
        if v < iou_min:
            why.append(f"the built roof follows its fitted planes over IoU {v:.3f} of its outline (< {iou_min})")
        if abs(hi - want_hi) > PLANE_TOL_M:
            why.append(f"its highest built point is {hi - want_hi:+.2f} m off the fitted {'ridge' if row['roof_form'] == 'gable' else 'high edge'}")
        if abs(lo - want_lo) > PLANE_TOL_M:
            why.append(f"its lowest built point is {lo - want_lo:+.2f} m off the fitted eave")
    elif judged["off"] or not judged["crossing"]:
        why.append(f"no built roof triangle over its outline lies on its fitted planes (the nearest misses by {off_err:.2f} m)")
    if level and (not on or out["iou"] < iou_min):
        flat = iou(ring, level)
        if flat >= STAND_IN_IOU:
            why.append(f"a LEVEL roof stands over {flat:.0%} of its outline: a flat stand-in for a roof measured {row['roof_form']}")
    out["why"] = "; ".join(why) or None
    return out


# --- the roof-form tables as an authority (tools/measured_massing.py expected_rows) --------------------------------------
#
# Two more pinned tables a measured group's "authority" may name, together or not at all:
#
#   "roof_fits": {"file": ..., "sha256": ..., "label": ...}    {"buildings": {key: {status, form, ground_m, n_roof, fits:
#                                                         {flat | shed | gable_long | gable_short | hip: its numbers}}}}
#                                                         (tools/lidar_roof_forms.py's fit, packed)
#   "roof_rule": {"file": ..., "sha256": ...}             {"forms_table_sha256": the roof_fits file's, "polygons": [{key,
#                                                         building_id, verdict, fit_why, low_slope_fall_m, tool {...},
#                                                         audit {...}, aerial_look {...}}]}: which fit may be built
#
# The field names are the Denver roof-form tables' (tracks/denver-grand-prix/source/buildings/roof_forms.fronting.json and
# roof_forms.compare.json), the first of this kind. With them pinned, every row's roof has a SECOND measurement behind it:

VERDICT_FLAT = "flat: confirmed by both"
VERDICT_PITCHED = "pitched: build"
VERDICT_HELD = "held"
FIT_FORMS = {"shed": "shed", "gable_long": "gable", "gable_short": "gable"}


def from_tables(row, fit, verdict, label, audited=True):
    """(why, None) or (None, the row the tables give) for one derived row (tools/measured_massing.py expected_rows), its
    fitted record (or None) and its line of the rule table (or None). ``label`` says whose the roof-form tables are.

      not in the rule table   the row is held: its roof has no second measurement
      flat: confirmed by both the row is unchanged but for its roof-form source line, which gains the fit's reading (and a
                              low-slope roof's fall, which is recorded and not built). The audit must call it flat too
      pitched: build          the row takes its fitted planes (roof_fit), the lidar ground those heights are over
                              (ground_navd88_m) and the eave as its wall (wall_h_m): what measured_massing then stands
      held                    the fit's own reasons (fit_why) join the row's hold; the audit's are already there

    ``audited`` is False where the group's own audit table has no line for this polygon: the row is then already held
    for that, the rule (which needs both measurements) decides nothing for it here, and it is returned as it is.

    A join that does not hold (another building id, a verdict the fit cannot back) is a refusal, never half a row."""
    key = row["key"]
    out = dict(row)
    if not audited:
        return None, out
    if verdict is None:
        out["hold"] = "; ".join(filter(None, [row.get("hold"), f"{label}: this polygon is not in it, so its roof form has no second measurement"]))
        return None, out
    if verdict.get("building_id") != row.get("building"):
        return f"{key}: the roof-form tables have it in building {verdict.get('building_id')!r}, the roofprint table in {row.get('building')!r}: the two do not join", None
    v = verdict.get("verdict")
    if v == VERDICT_HELD:
        if verdict.get("fit_why"):
            out["hold"] = "; ".join(filter(None, [row.get("hold"), f"{label}: {verdict['fit_why']}"]))
        return None, out
    if not isinstance(fit, dict) or fit.get("form") is None:
        return f"{key}: the rule table says {v!r}, but the fitted table holds no form for it: the two do not join", None
    form = fit["form"]
    f = (fit.get("fits") or {}).get(form)
    if not isinstance(f, dict):
        return f"{key}: the fitted table names {form!r} without its numbers", None
    if v == VERDICT_FLAT:
        if row["roof_form"] != "flat":
            return f"{key}: the rule table says {v!r}, the audit {row['roof_form']!r}: the two do not join", None
        said = f"{label}, 2020 lidar: {form}, residual {f['rms_m']} m over {fit['n_roof']} roof points"
        if verdict.get("low_slope_fall_m") is not None:
            said += f" (one low-slope plane falling {verdict['low_slope_fall_m']} m across the roof: recorded, stood flat)"
        out["roof_form_source"] = f"{row['roof_form_source']}; {said}"
        return None, out
    if v != VERDICT_PITCHED:
        return f"{key}: the rule table's verdict {v!r} is not one this reads", None
    if form not in FIT_FORMS:
        return f"{key}: the rule table says {v!r} of a {form}, which is not a form measured massing stands", None
    if not _number(fit.get("ground_m")):
        return f"{key}: the fitted table gives no lidar ground (ground_m) for the heights of its fit", None
    if form == "shed":
        if not isinstance(f.get("ref_lonlat"), list):
            return f"{key}: the fitted shed has no ref_lonlat", None
        out["roof_fit"] = {"ref_lonlat": f["ref_lonlat"], "h_m": f["h_c_m"], "gx": f["gx"], "gy": f["gy"], "low_m": f["low_m"],
                           "high_m": f["high_m"], "rms_m": f["rms_m"], "kept": f["kept"], "n_roof": fit["n_roof"]}
        low, slope = f["low_m"], math.degrees(math.atan(math.hypot(f["gx"], f["gy"])))
    else:
        out["roof_fit"] = {"ridge_axis": "short" if form == "gable_short" else "long", "ridge_m": f["ridge_m"], "eave_m": f["eave_m"],
                           "pitch": f["pitch"], "rms_m": f["rms_m"], "kept": f["kept"], "n_roof": fit["n_roof"]}
        low, slope = f["eave_m"], math.degrees(math.atan(f["pitch"]))
    a = verdict.get("audit") or {}
    look = (verdict.get("aerial_look") or {}).get("note")
    out["roof_form"] = FIT_FORMS[form]
    out["ground_navd88_m"] = fit["ground_m"]
    out["wall_h_m"] = low
    out["roof_form_source"] = (
        f"{label}, 2020 lidar: {form}, {slope:.1f} deg, residual {f['rms_m']} m over {fit['n_roof']} roof points, "
        f"{f['kept']:.0%} kept; its heights are over the lidar ground {fit['ground_m']} m, and the wall is its eave. "
        f"Agreed by the audit: {a.get('roof_form')}, planes at {a.get('dominant_slope_deg')}"
        + (f" / {a['second_plane_slope_deg']}" if a.get("second_plane_slope_deg") is not None else "")
        + f" deg, height verdict {a.get('height_verdict')}" + (f". Aerial: {look}" if look else "")
        + f". Before the fit: {row['roof_form_source']}")
    return None, out

