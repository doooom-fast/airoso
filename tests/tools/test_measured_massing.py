"""Measured massing (2026-12-02, opt-in; Denver Grand Prix first): tools/measured_massing.py's strict rows, holds, the pinned
authority tables and the rows derived from them, the neutral material's binding, the scanline overlap; tools/building_gate.py
on small built scenes; the opt-in's reach (Denver only) and Denver's own pilot rows. Plain ``test_*`` functions for
tests/run_tests.py; bpy and mathutils are stubbed.

A row says what frame its footprint is in (2026-12-03, after Denver's first roofprints stood 1.12 m off the road): the
frame tests are under "the frame" below.

The four controls PLAYBOX Codex ran on the first gate (2026-12-03, bridge request 70), each of which passed then and must
fail: a row's source id changed (test_control_1_*), a held row deleted from the rows (test_control_2_*), a row twice
(test_control_3_*), a collider missing (test_control_4_*). And its fifth, on the corrected build (bridge request 107): the
collider's lower vertices raised off the ground with its top left in place (test_control_5_*). And its sixth (bridge
request 118): a 2.60 m clear opening cut in one collider face of a long outline, which a share of the outline cannot see
(test_control_6_*).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import building_gate as gate  # noqa: E402
import measured_massing as mm  # noqa: E402

DENVER = ROOT / "tracks" / "denver-grand-prix"
ORIGIN = {"lon": -104.9849, "lat": 39.7401, "elev_m": 1580.0}
M_LON, M_LAT = mm.meters_per_degree(ORIGIN["lat"])
TRACK = {"served_as": "track-frame", "how": "fetched in the track's own frame (a test)"}
SERVED = "drcog-map-service-wgs84"


def _row(**over):
    r = {"key": "a1", "building": 7, "footprint_lonlat": [[-104.9840, 39.7402], [-104.9838, 39.7402], [-104.9838, 39.7404],
                                                         [-104.9840, 39.7404]],
         "wall_h_m": 16.76, "ground_navd88_m": 1608.12, "roof": "tan", "source": "a roofprint, 55 ft over its ground",
         "roof_form": "flat", "roof_form_source": "a roof audit: a plane at 1.5 deg, no continuous rim", "frame": dict(TRACK)}
    r.update(over)
    return r


def _less(key):
    r = _row()
    del r[key]
    return r


# --- the rows -----------------------------------------------------------------------------------------------------------

def test_a_good_row_is_taken_as_it_is():
    why, row = mm.check_row(_row())
    assert why is None
    assert row["wall_h_m"] == 16.76 and row["ground_navd88_m"] == 1608.12 and row["roof"] == "tan"
    assert row["footprint_lonlat"] == _row()["footprint_lonlat"] and row["source"]
    assert mm.check_row(_row(_note="looked at on the aerial", wall_h_m=17))[0] is None       # notes ride; an integer is a number


def test_a_row_without_a_source_is_refused():
    for r in (_less("source"), _row(source=""), _row(source="   "), _row(source=None), _row(source=12)):
        why, row = mm.check_row(r)
        assert row is None and "no source" in why


def test_a_height_is_a_number_or_nothing():
    for h in (True, False, "16.76", None, 0, -3.0, float("nan"), float("inf"), 5000, [16.76]):
        why, row = mm.check_row(_row(wall_h_m=h))
        assert row is None and "wall_h_m" in why, h
    assert "wall_h_m" in mm.check_row(_less("wall_h_m"))[0]


def test_a_ground_is_a_number_or_nothing():
    for g in (True, "1608.12", None, float("nan"), [1608.12]):
        why, row = mm.check_row(_row(ground_navd88_m=g))
        assert row is None and "ground_navd88_m" in why, g
    assert "ground_navd88_m" in mm.check_row(_less("ground_navd88_m"))[0]


def test_a_look_is_refused_not_dropped():
    for extra in ({"form": "hip"}, {"form": "flat"}, {"skin": "tiltup"}, {"parapet_m": 0.7}, {"ridge_h_m": 20.0},
                  {"class": "commercial"}, {"rooftop_units": []}, {"set_in": {"ground_navd88": 1.0}}, {"off_terrain": True}):
        why, row = mm.check_row(_row(**extra))
        assert row is None and list(extra)[0] in why and "no form, skin, parapet or ridge" in why, extra


def test_a_roof_is_a_colour_class_read_off_the_aerial():
    for roof in ("shingle", "NAIP", "TAN", None, True, 3):
        why, row = mm.check_row(_row(roof=roof))
        assert row is None and "roof" in why, roof
    for roof in mm.ROOF_CLASSES:
        assert mm.check_row(_row(roof=roof))[0] is None


def test_a_footprint_is_a_ring_of_lonlat_numbers():
    good = _row()["footprint_lonlat"]
    for ring in (good[:2], [], None, "ring", [[-104.98, 39.74, 5.0]] * 4, [["-104.98", "39.74"]] * 4, [[True, False]] * 4,
                 [[-204.98, 39.74], [-104.98, 39.74], [-104.98, 39.75]], [[-104.98, 99.0], [-104.98, 39.74], [-104.97, 39.74]],
                 [[-104.98, 39.74]] * 4):
        why, row = mm.check_row(_row(footprint_lonlat=ring))
        assert row is None and "footprint" in why, ring


def test_a_key_and_a_building_id_are_what_they_say():
    for k in (None, "", "  ", 12, True):
        assert "key" in mm.check_row(_row(key=k))[0]
    assert "object" in mm.check_row(["key", "a1"])[0]
    assert "building" in mm.check_row(_row(building=True))[0]
    assert "building" in mm.check_row(_row(building=1.5))[0]
    assert mm.check_row(_row(building="173"))[0] is None and mm.check_row(_less("building"))[0] is None


def test_the_author_stands_it_flat_at_its_measured_elevation():
    why, row = mm.author_row(_row(), 1580.0)
    assert why is None and row["form"] == "flat" and row["skin"] == "tiltup"
    assert row["set_in"] == {"ground_navd88": 1608.12}
    assert abs(row["roof_z_m"] - (1608.12 - 1580.0 + 16.76)) < 1e-9
    assert abs(mm.roof_z(_row(), 1580.0) - row["roof_z_m"]) < 1e-9
    assert "ground_navd88_m" not in row and "parapet_m" not in row and "ridge_h_m" not in row
    assert not {"roof_form", "roof_form_source", "roof_rim_m", "hold", "frame"} & set(row)   # judged before; not the author's keys
    assert mm.author_row(_row(wall_h_m="16"), 1580.0) == (mm.check_row(_row(wall_h_m="16"))[0], None)


# --- flat is a measurement, and a hold is a reason ----------------------------------------------------------------------

def test_a_roof_form_is_measured_and_says_by_whom():
    for r in (_less("roof_form"), _row(roof_form=""), _row(roof_form=None), _row(roof_form=True)):
        assert "roof_form" in mm.check_row(r)[0]
    for r in (_less("roof_form_source"), _row(roof_form_source="  "), _row(roof_form_source=7)):
        assert "roof_form_source" in mm.check_row(r)[0]
    why, row = mm.check_row(_row(roof_form="pitched"))
    assert why is None and row["roof_form"] == "pitched"            # a measured pitched roof is a valid ROW; it is held


def test_a_row_is_held_by_its_hold_its_form_or_its_rim():
    assert mm.hold_of(mm.check_row(_row())[1]) is None
    h = mm.hold_of(mm.check_row(_row(hold="lidar high: possible canopy"))[1])
    assert h == "lidar high: possible canopy"
    h = mm.hold_of(mm.check_row(_row(roof_form="mixed/unresolved"))[1])
    assert "measured 'mixed/unresolved', not flat" in h
    h = mm.hold_of(mm.check_row(_row(roof_rim_m=0.45))[1])
    assert "raised rim of 0.45 m" in h
    assert mm.hold_of(mm.check_row(_row(roof_rim_m=0))[1]) is None
    h = mm.hold_of(mm.check_row(_row(hold="no roof in 2020", roof_form="unresolved", roof_rim_m=0.3))[1])
    assert h.count(";") == 2 and h.startswith("no roof in 2020")


def test_a_hold_and_a_rim_are_what_they_say_or_refused():
    for hold in ("", "  ", None, True, 3, ["x"]):
        why, row = mm.check_row(_row(hold=hold))
        assert row is None and "hold" in why, hold
    for rim in (True, "0.4", -0.1, 25, float("nan")):
        why, row = mm.check_row(_row(roof_rim_m=rim))
        assert row is None and "roof_rim_m" in why, rim


# --- the frame: a row says what frame its footprint is in ---------------------------------------------------------------

def test_a_row_says_what_frame_its_footprint_is_in():
    assert mm.check_row(_row())[1]["frame"] == TRACK
    for bad in (_less("frame"), _row(frame=None), _row(frame="track-frame"), _row(frame=[]), _row(frame={})):
        why, row = mm.check_row(bad)
        assert row is None and "frame" in why, bad.get("frame")
    assert "no frame" in mm.check_row(_less("frame"))[0]
    why, row = mm.check_row(_row(frame={"served_as": "wgs84"}))
    assert row is None and "served_as is 'wgs84'" in why and "track-frame" in why and SERVED in why
    why, row = mm.check_row(_row(frame=dict(TRACK, datum="NAD83")))
    assert row is None and "its frame carries datum" in why
    # in the track frame, and it says how that is known; a ring already there records no move
    assert "not how that is known" in mm.check_row(_row(frame={"served_as": "track-frame"}))[0]
    for how in ("", "  ", 7, None):
        assert mm.check_row(_row(frame={"served_as": "track-frame", "how": how}))[1] is None, how
    assert "is not moved" in mm.check_row(_row(frame=dict(TRACK, shift_m=[0.866, -0.713])))[0]
    assert mm.FRAME_TRACK == "track-frame" and SERVED in mm.FRAME_DISPLACED


def test_a_row_from_the_drcog_service_records_its_correction_or_is_refused():
    """the DRCOG map service's WGS 84 stands 1.12 m off Denver's road: a row from it says what moved it into the track frame"""
    why, row = mm.check_row(_row(frame={"served_as": SERVED, "shift_m": [0.866, -0.713]}))
    assert why is None and row["frame"] == {"served_as": SERVED, "shift_m": [0.866, -0.713]}
    for frame in ({"served_as": SERVED}, {"served_as": SERVED, "shift_m": None}, {"served_as": SERVED, "shift_m": [0, 0]},
                  {"served_as": SERVED, "shift_m": [0.0, 0.0]}, {"served_as": SERVED, "shift_m": ["0.866", "-0.713"]},
                  {"served_as": SERVED, "shift_m": [0.866]}, {"served_as": SERVED, "shift_m": 0.866},
                  {"served_as": SERVED, "shift_m": [True, False]}, {"served_as": SERVED, "shift_m": [86.6, -71.3]},
                  {"served_as": SERVED, "shift_m": [float("nan"), -0.713]}, {"served_as": SERVED, "how": "as served"}):
        why, row = mm.check_row(_row(frame=frame))
        assert row is None and "records no correction" in why and SERVED in why, frame
    assert "stands off the road" in mm.check_row(_row(frame={"served_as": SERVED}))[0]
    # the author takes neither: the refusal is check_row's, and a refused row is never stood
    assert mm.author_row(_row(frame={"served_as": SERVED}), 1580.0)[1] is None
    assert mm.author_row(_less("frame"), 1580.0)[1] is None


def test_the_frame_is_the_caches_to_say_and_the_gate_refuses_a_block_that_does_not():
    with tempfile.TemporaryDirectory() as d:
        auth = _write_tables(Path(d), ONE)
        rows, why = mm.expected_rows(Path(d), auth)
        assert why == [] and rows[0]["frame"] == TRACK
        # the rows file cannot say otherwise, drop it, or relabel it
        for frame in (None, {"served_as": SERVED, "shift_m": [0.866, -0.713]}, dict(TRACK, how="by hand")):
            bad = [dict(rows[0])]
            if frame is None:
                del bad[0]["frame"]
            else:
                bad[0]["frame"] = frame
            assert any("row a1: its frame is not the tables'" in w for w in mm.compare_rows(bad, rows)), frame

    def recached(frame):
        """the block built as it should be; then its cache restated with another frame (or none) and re-pinned"""
        with tempfile.TemporaryDirectory() as d:
            tmp = _project(Path(d), ONE)
            cp = tmp / "source/cache.json"
            cache = json.loads(cp.read_text(encoding="utf-8"))
            for r in cache:
                r.pop("frame", None)
                if frame is not None:
                    r["frame"] = dict(frame)
            cp.write_text(json.dumps(cache, indent=1) + "\n", encoding="utf-8")
            cfg = json.loads((tmp / "track.config.json").read_text(encoding="utf-8"))
            cfg["scenery"]["bespoke"]["blocks"][0]["authority"]["cache"]["sha256"] = mm.sha256_file(cp)
            (tmp / "track.config.json").write_text(json.dumps(cfg), encoding="utf-8")
            return gate.run(tmp)

    assert recached(TRACK)["verdict"] == "PASS"
    # a cache with no frame on its rows: no row can be derived, and the gate fails with the reason
    _refused(recached(None), "block a1: no frame")
    # a cache from the DRCOG service with no correction recorded: refused, though the building stands exactly on its row
    _refused(recached({"served_as": SERVED}), "block a1: its footprint is from 'drcog-map-service-wgs84'", "records no correction")
    _refused(recached({"served_as": "wgs84"}), "block a1: its frame's served_as is 'wgs84'")
    # the same source with its correction on record is a row like any other, and the report says how the rows were served
    rep = _run([_poly("a1", 11, 7, 80, 20, 100, 42, 16.76, frame={"served_as": SERVED, "shift_m": [0.866, -0.713]})])
    assert rep["verdict"] == "PASS" and rep["frames"] == {SERVED: 1} and rep["rows"][0]["frame"]["shift_m"] == [0.866, -0.713]
    assert _run(TWO)["frames"] == {"track-frame": 3}


def test_the_gate_cannot_see_a_block_moved_with_its_rows():
    """SAID, NOT FIXED: the build and the rows carry the same longitude and latitude, so a block whose tables are all off the
    road by one vector still reads IoU 1.0. That is why the frame is declared and the source cross-checked elsewhere."""
    there = _run(ONE)
    moved = _run([_poly("a1", 11, 7, 80 - 0.866, 20 + 0.713, 100 - 0.866, 42 + 0.713, 16.76)])
    assert there["verdict"] == moved["verdict"] == "PASS" and there["iou_min"] == moved["iou_min"] == 1.0


# --- the scene: a project with pinned tables, the rows derived from them, and a built gate OBJ ---------------------------

def _poly(key, oid, bid, e0, n0, e1, n1, h, *, ground_ft=5276, form="flat/low-slope", verdict="agree", hold=None, held=None,
          rim=None, in_audit=True, in_plan=True, post_2020=False, hole=None, frame=TRACK):
    return {"key": key, "oid": oid, "bid": bid, "box": (e0, n0, e1, n1), "h": h, "ground_ft": ground_ft, "form": form,
            "verdict": verdict, "hold": hold, "held": held, "rim": rim, "in_audit": in_audit, "in_plan": in_plan,
            "post_2020": post_2020, "hole": hole, "frame": frame}


ONE = [_poly("a1", 11, 7, 80, 20, 100, 42, 16.76)]
TWO = [_poly("a1", 11, 7, 80, 20, 100, 42, 16.76), _poly("a2", 12, 7, 100, 20, 118, 42, 9.14),
       _poly("b1", 30, 9, 30, 25, 60, 50, 22.56, ground_ft=5274, form="mixed/unresolved", hold="roof form unresolved")]


def _ll(e, n):
    return [ORIGIN["lon"] + e / M_LON, ORIGIN["lat"] + n / M_LAT]


def _ring(p):
    e0, n0, e1, n1 = p["box"]
    return [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]


def _write_tables(tmp: Path, polys):
    """the four authority tables of a test block, and the authority spec that pins them"""
    src = tmp / "source"
    src.mkdir(parents=True, exist_ok=True)
    table = [{"key": p["key"], "object_id": p["oid"], "building_id": p["bid"], "type": "Commercial", "drcog_height_m": p["h"],
              "ground_ft": p["ground_ft"], "held": p["held"], "post_2020": p["post_2020"], "lidar_verdict": "agree",
              "lidar_2020": {"p95_m": p["h"] + 0.2, "n_roof": 500, "ground_m": round(p["ground_ft"] * 0.3048 + 0.3, 2)}} for p in polys]
    plan = [{"key": p["key"], "footprint_lonlat": [_ll(e, n) for e, n in _ring(p)], "roof": "tan", "class": "commercial",
             "form": "flat_parapet", "wall_h_m": round(p["h"], 1), "skin": "tiltup"} for p in polys if p["in_plan"]]
    audit = {"_whose": "a test audit", "rows": {p["key"]: {
        "building_id": p["bid"], "stereo_height_m": p["h"], "verdict": p["verdict"], "ground_z_m": 1608.4,
        "height_p10_m": p["h"] - 0.5, "height_p50_m": p["h"] - 0.2, "height_p95_m": p["h"] + 0.2, "roof_form": p["form"],
        "dominant_slope_deg": 1.4 if p["form"] == "flat/low-slope" else 25.6, "plane_inlier_share": 0.9, "second_plane_slope_deg": None,
        "second_plane_share": 0, "edge_rim": "supported raised rim" if p["rim"] else "no continuous rim resolved",
        "edge_rim_est_m": p["rim"], "edge_sectors_usable": 10, "edge_sectors_raised": 9 if p["rim"] else 1, "source_hold": None,
        "hold_or_review": p["hold"]} for p in polys if p["in_audit"]}}
    cache = [dict({"key": p["key"], "geom": [_ll(e, n) for e, n in _ring(p)]},
                  **({"holes": [[_ll(e, n) for e, n in _ring({"box": p["hole"]})]]} if p.get("hole") else {}),
                  **({"frame": dict(p["frame"])} if p.get("frame") is not None else {})) for p in polys if p["in_plan"]]
    for name, doc in (("table", table), ("plan", plan), ("cache", cache), ("audit", audit)):
        (src / f"{name}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    order = []
    for p in polys:
        if p["bid"] not in order:
            order.append(p["bid"])
    return _pin(tmp, order)


def _pin(tmp: Path, buildings):
    return {"buildings": list(buildings),
            "table": {"file": "source/table.json", "sha256": mm.sha256_file(tmp / "source/table.json"), "label": "the test roofprints"},
            "plan": {"file": "source/plan.json", "sha256": mm.sha256_file(tmp / "source/plan.json")},
            "cache": {"file": "source/cache.json", "sha256": mm.sha256_file(tmp / "source/cache.json")},
            "audit": {"file": "source/audit.json", "sha256": mm.sha256_file(tmp / "source/audit.json"), "label": "the test audit"}}


def _project(tmp: Path, polys=None, *, accept=None, unbuilt=(), no_collider=(), no_walls=(), roof_dz=0.0, shift=0.0,
             wall_on_road=False, extra_roof=False, measured=True, other_group=False, rows=None, lap_n=0.0, build_held=(),
             ground_cell=5.0, ground_box=(0, 0, 140, 70), collider_tri_m=None, collider_from=None, wall_from=None, gap=None,
             openings=()):
    """a project: tables pinned in the config, the rows derived from them (or ``rows(expected)``), and the gate OBJ of the
    block built as it should be: each standing row's walls, roof and collider. The lap runs west-east along N = lap_n.
    ``collider_from`` / ``wall_from``: the height that mesh starts at instead of below the ground (28.0). ``gap``:
    {"mesh": "collider" | "wall", "face": i, "band": (lo, hi)}: that one face of that mesh has nothing between lo and hi.
    ``openings``: [{"mesh", "face", "from", "to", "top"}]: a clear opening in that face of that mesh, from ``from`` m to
    ``to`` m along it, from below the ground up to the height ``top`` (default 4.5 m over the ground); the mesh above it stays."""
    polys = ONE if polys is None else polys
    auth = _write_tables(tmp, polys)
    group = {"file": "rows.json", "measured": True, "authority": auth} if measured else {"file": "rows.json", "auto": True}
    if accept is not None:
        group["accept_holds"] = accept
    if collider_tri_m is not None:
        group["collider_tri_m"] = collider_tri_m
    groups = [group] + ([{"file": "rows.json", "auto": True}] if other_group else [])
    (tmp / "track.config.json").write_text(json.dumps({"scenery": {"bespoke": {"blocks": groups}}}), encoding="utf-8")
    expected, why = mm.expected_rows(tmp, auth)
    assert why == [], why
    (tmp / "rows.json").write_text(json.dumps(expected if rows is None else rows(json.loads(json.dumps(expected)))), encoding="utf-8")
    (tmp / "data").mkdir(parents=True, exist_ok=True)
    (tmp / "data" / "centerline.local.json").write_text(json.dumps(
        {"origin": ORIGIN, "points_xyz_m": [[float(x), 28.0, lap_n] for x in range(-60, 260, 3)]}), encoding="utf-8")
    out, n = [], [0]

    def obj(name, pts, faces):
        out.append(f"o {name}")
        out.extend(f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in pts)
        out.extend("f " + " ".join(str(n[0] + i + 1) for i in f) for f in faces)
        n[0] += len(pts)

    def skirt(name, ring, bottom, top, gaps=None, cuts=None):   # triangles, as the kn5's gate OBJ has them
        m = len(ring)
        if cuts:                                           # a face with openings: full height beside them, a lintel over them
            pts, fcs = [], []
            for i in range(m):
                (x0, z0), (x1, z1) = ring[i], ring[(i + 1) % m]
                length = math.hypot(x1 - x0, z1 - z0)
                mine = sorted(c for c in cuts if c[0] == i)
                marks = sorted({0.0, length} | {v for _f, a, b, _t in mine for v in (max(0.0, a), min(length, b))})
                for s0, s1 in zip(marks, marks[1:]):
                    lo = max([bottom] + [ct for _f, a, b, ct in mine if a <= (s0 + s1) / 2 <= b])
                    if lo >= top:
                        continue
                    k = len(pts)
                    p0 = (x0 + (x1 - x0) * s0 / length, z0 + (z1 - z0) * s0 / length)
                    p1 = (x0 + (x1 - x0) * s1 / length, z0 + (z1 - z0) * s1 / length)
                    pts += [(p0[0], lo, p0[1]), (p1[0], lo, p1[1]), (p1[0], top, p1[1]), (p0[0], top, p0[1])]
                    fcs += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            obj(name, pts, fcs)
            return
        if not gaps:
            obj(name, [(x, bottom, z) for x, z in ring] + [(x, top, z) for x, z in ring],
                [t for i in range(m) for t in ((i, (i + 1) % m, m + (i + 1) % m), (i, m + (i + 1) % m, m + i))])
            return
        pts, fcs = [], []                                  # one face at a time: a face with a gap is two bands
        for i in range(m):
            (x0, z0), (x1, z1) = ring[i], ring[(i + 1) % m]
            for lo, hi in ([(bottom, gaps[i][0]), (gaps[i][1], top)] if i in gaps else [(bottom, top)]):
                k = len(pts)
                pts += [(x0, lo, z0), (x1, lo, z1), (x1, hi, z1), (x0, hi, z0)]
                fcs += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        obj(name, pts, fcs)
    gx0, gz0, gx1, gz1 = ground_box                         # the built ground: a grid of ground_cell m squares, two triangles each
    nx, nz = max(1, round((gx1 - gx0) / ground_cell)), max(1, round((gz1 - gz0) / ground_cell))
    gp = [(gx0 + (gx1 - gx0) * i / nx, 28.0, gz0 + (gz1 - gz0) * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    gf = [t3 for j in range(nz) for i in range(nx)
          for t3 in ((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1), (j * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))]
    obj("1GRASS_0", gp, gf)
    z_road = min(p["box"][1] for p in polys)
    road_n1 = z_road + 1.0 if wall_on_road else z_road - 4.0       # a road along the south side: under the wall, or 4 m clear
    obj("1ROAD_road", [(-100, 28.02, z_road - 20), (300, 28.02, z_road - 20), (300, 28.02, road_n1), (-100, 28.02, road_n1)],
        [(0, 1, 2), (0, 2, 3)])
    acc = accept or {}
    for p, e in zip([q for q in polys if q["in_plan"]], expected):
        held = mm.hold_of(e) is not None
        if p["key"] in unbuilt or (held and p["key"] not in acc and p["key"] not in build_held):
            continue
        ring = [(x + shift, z) for x, z in _ring(p)]
        top = mm.roof_z(e, ORIGIN["elev_m"]) + roof_dz
        gaps = lambda mesh: {gap["face"]: gap["band"]} if gap and gap["mesh"] == mesh else None
        cuts = lambda mesh: [(o["face"], o["from"], o["to"], o.get("top", 28.0 + 4.5)) for o in openings if o["mesh"] == mesh]
        if p["key"] not in no_walls:
            skirt(f"BUILDING_TILTUP_SETIN_{p['key']}", ring, 27.85 if wall_from is None else wall_from, top, gaps("wall"), cuts("wall"))
        obj(f"ROOFTOP_TAN_{p['key']}", [(x, top, z) for x, z in ring], [(0, 1, 2), (0, 2, 3)])
        if p["key"] not in no_collider:
            cx, cz = sum(x for x, _ in ring) / 4, sum(z for _, z in ring) / 4
            inset = [(x + (cx - x) / math.hypot(cx - x, cz - z) * 0.03, z + (cz - z) / math.hypot(cx - x, cz - z) * 0.03) for x, z in ring]
            skirt(f"1WALL_TILTUP_{p['key']}", inset, 27.85 if collider_from is None else collider_from, top, gaps("collider"),
                  cuts("collider"))
    if extra_roof:
        obj("ROOFTOP_WHITE_x", [(250, 40.0, 250), (260, 40.0, 250), (260, 40.0, 260)], [(0, 1, 2)])
    (tmp / "data" / "track.obj").write_text("\n".join(out) + "\n", encoding="utf-8")
    return tmp


def _run(polys=None, **kw):
    with tempfile.TemporaryDirectory() as d:
        return gate.run(_project(Path(d), polys, **kw))


def _refused(rep, *needles):
    """the gate failed, and one refusal carries every needle"""
    assert rep["verdict"] == "FAIL", rep["refused_rows"]
    assert any(all(n in w for n in needles) for w in rep["refused_rows"]), (needles, rep["refused_rows"])
    return True


# --- the group, its authority and the neutral material ------------------------------------------------------------------

def _auth():
    return {"buildings": [7], "table": {"file": "t.json", "sha256": "a" * 64, "label": "the roofprints"},
            "plan": {"file": "p.json", "sha256": "b" * 64}, "cache": {"file": "c.json", "sha256": "d" * 64},
            "audit": {"file": "a.json", "sha256": "c" * 64, "label": "the audit"}}


def _group(**over):
    return dict({"file": "rows.json", "measured": True, "authority": _auth()}, **over)


def test_measured_is_true_or_refused():
    assert mm.check_group(_group()) == []
    for v in (1, "true", "yes", False, None, {}):
        g = _group(measured=v)
        assert mm.is_measured(g) and any("must be true" in w for w in mm.check_group(g)), v
    assert not mm.is_measured({"file": "rows.json", "auto": True})
    g = _group()
    del g["file"]
    assert any("file" in w for w in mm.check_group(g))


def test_a_measured_group_takes_no_look():
    for k in mm.GROUP_REFUSED:
        out = mm.check_group(_group(**{k: 1}))
        assert len(out) == 1 and k in out[0] and "not a measurement" in out[0]
    assert mm.check_group(_group(building_clear_m=0.0, collider_tri_m=14.5, rim_step_m=1.0, auto=True, _doc="x")) == []


def test_a_measured_group_names_its_authority():
    g = _group()
    del g["authority"]
    assert any("names its \"authority\"" in w for w in mm.check_group(g))
    assert any("is an object" in w for w in mm.check_group(_group(authority=[7])))
    for ids in ([], None, 7, [7, 7], [True], ["7"], [7.0]):
        assert any("authority.buildings" in w for w in mm.check_group(_group(authority=dict(_auth(), buildings=ids)))), ids
    for name in mm.AUTHORITY_TABLES:
        less = {k: v for k, v in _auth().items() if k != name}
        assert any(f"authority.{name} names a file" in w for w in mm.check_group(_group(authority=less)))
        for sha in (None, "", "abc", "A" * 64, "g" * 64, 5):
            a = _auth()
            a[name] = dict(a[name], sha256=sha)
            assert any(f"authority.{name}.sha256" in w and "unpinned" in w for w in mm.check_group(_group(authority=a))), (name, sha)
    for name in ("table", "audit"):
        a = _auth()
        del a[name]["label"]
        assert any(f"authority.{name}.label" in w for w in mm.check_group(_group(authority=a)))
    assert any("authority carries tolerance" in w for w in mm.check_group(_group(authority=dict(_auth(), tolerance=1))))
    assert mm.check_group(_group(authority=dict(_auth(), _doc="why"))) == []


def test_a_hold_is_accepted_for_a_reason_or_not_at_all():
    assert mm.check_group(_group(accept_holds={"a1": "the tower's cutout is roofed by its podium"})) == []
    for acc in (["a1"], "a1", True, 3):
        assert any("accept_holds" in w for w in mm.check_group(_group(accept_holds=acc))), acc
    for why in ("", "  ", None, True, 1):
        out = mm.check_group(_group(accept_holds={"a1": why}))
        assert len(out) == 1 and "gives no reason" in out[0], why
    assert mm.accepted({"accept_holds": {"a1": "x"}}) == {"a1": "x"} and mm.accepted({}) == {}


def test_an_acceptance_that_accepts_nothing_is_refused():
    rows = [mm.check_row(_row())[1], mm.check_row(_row(key="a2", hold="lidar low"))[1]]
    assert mm.stale_acceptances(rows, {"accept_holds": {"a2": "looked at"}}) == []
    out = mm.stale_acceptances(rows, {"accept_holds": {"a1": "x", "zz": "y", "a2": "looked at"}})
    assert len(out) == 2 and "'a1', which is not held" in out[0] and "'zz', which is not a row" in out[1]
    assert mm.stale_acceptances(rows, {}) == []


def test_the_walls_wear_the_neutral_material_or_the_run_is_refused():
    bound = {"diffuse": "assets/textures/" + mm.NEUTRAL_DIFFUSE, "normal": "assets\\textures\\" + mm.NEUTRAL_NORMAL}
    assert mm.neutral_refusals({"BUILDING_TILTUP"}, {"BUILDING_TILTUP": bound}) == []
    assert len(mm.neutral_refusals({"BUILDING_TILTUP", "FARBLOCK_TILTUP"}, {"BUILDING_TILTUP": bound})) == 1
    out = mm.neutral_refusals({"BUILDING_TILTUP"}, {})
    assert len(out) == 1 and "binds nothing + nothing" in out[0]
    out = mm.neutral_refusals({"BUILDING_TILTUP"}, {"BUILDING_TILTUP": dict(bound, normal="assets/textures/tiltup_wall_normal.jpg")})
    assert len(out) == 1 and "tiltup_wall_normal.jpg" in out[0]
    assert mm.neutral_refusals(set(), {}) == []
    assert (ROOT / "assets" / "textures" / mm.NEUTRAL_DIFFUSE).exists() and (ROOT / "assets" / "textures" / mm.NEUTRAL_NORMAL).exists()
    # the collider rides its own row, and that row is bound the same way or refused
    out = mm.neutral_refusals({"BUILDING_TILTUP", mm.COLLIDER_ROW}, {"BUILDING_TILTUP": bound})
    assert len(out) == 1 and "1WALL_TILTUP" in out[0]
    assert mm.neutral_refusals({"BUILDING_TILTUP", mm.COLLIDER_ROW}, {"BUILDING_TILTUP": bound, "1WALL_TILTUP": bound}) == []


def test_a_roof_wears_its_classes_own_file_named_by_the_track():
    tan = {"diffuse": "assets/textures/roof_tan_diffuse.jpg"}
    assert mm.roof_refusals({"ROOFTOP_TAN"}, {"ROOFTOP_TAN": tan}) == []
    out = mm.roof_refusals({"ROOFTOP_TAN", "ROOFTOP_WHITE"}, {"ROOFTOP_TAN": tan})
    assert len(out) == 1 and "ROOFTOP_WHITE" in out[0] and "binds nothing, not roof_white_diffuse.jpg" in out[0] and "falling back" in out[0]
    out = mm.roof_refusals({"ROOFTOP_TAN"}, {"ROOFTOP_TAN": {"diffuse": "assets/textures/roof_dark_diffuse.jpg"}})
    assert len(out) == 1 and "roof_dark_diffuse.jpg, not roof_tan_diffuse.jpg" in out[0]
    assert "not a colour class" in mm.roof_refusals({"ROOFTOP_SHINGLE"}, {})[0]
    assert mm.roof_refusals(set(), {}) == []
    for name in mm.ROOF_DIFFUSE.values():
        assert (ROOT / "assets" / "textures" / name).exists(), name
    assert set(mm.ROOF_DIFFUSE) == set(mm.ROOF_CLASSES)


# --- the authority: pinned tables, the derived rows, the comparison ------------------------------------------------------

def test_the_expected_rows_are_every_roofprint_of_the_declared_buildings():
    with tempfile.TemporaryDirectory() as d:
        auth = _write_tables(Path(d), TWO)
        rows, why = mm.expected_rows(Path(d), auth)
        assert why == [] and [r["key"] for r in rows] == ["a1", "a2", "b1"] and [r["building"] for r in rows] == [7, 7, 9]
        assert [r["wall_h_m"] for r in rows] == [16.76, 9.14, 22.56] and rows[2]["ground_navd88_m"] == round(5274 * 0.3048, 2)
        assert [r["roof_form"] for r in rows] == ["flat", "flat", "mixed/unresolved"]
        assert "hold" not in rows[0] and rows[2]["hold"] == "the test audit: roof form unresolved"
        assert "the test roofprints: roofprint 11 of building 7" in rows[0]["source"] and "the test audit: agree" in rows[0]["source"]
        assert "the test audit, 2020 lidar: flat/low-slope" in rows[0]["roof_form_source"] and "edge rim:" in rows[0]["roof_form_source"]
        assert all(mm.check_row(r)[0] is None for r in rows) and mm.compare_rows(rows, rows) == []
        # the declared order is the order; a building not declared is not in the set
        rows2, _ = mm.expected_rows(Path(d), dict(auth, buildings=[9]))
        assert [r["key"] for r in rows2] == ["b1"]
        assert any("building 99: no roofprint" in w for w in mm.expected_rows(Path(d), dict(auth, buildings=[7, 99]))[1])


def test_the_tables_holds_all_reach_the_row():
    polys = [_poly("a1", 11, 7, 80, 20, 100, 42, 16.76, held="over the road", post_2020=True, verdict="lidar high", hold="possible canopy",
                   rim=0.4),
             _poly("a2", 12, 7, 100, 20, 118, 42, 9.14, in_audit=False)]
    with tempfile.TemporaryDirectory() as d:
        rows, why = mm.expected_rows(Path(d), _write_tables(Path(d), polys))
    assert why == []
    h = rows[0]["hold"]
    assert "the test roofprints: over the road" in h and "no roof stood there in the 2020 lidar" in h
    assert "height verdict 'lidar high'" in h and "the test audit: possible canopy" in h and rows[0]["roof_rim_m"] == 0.4
    assert "raised rim of 0.4 m" in mm.hold_of(rows[0])
    assert rows[1]["roof_form"] == "unresolved" and "is not in it" in rows[1]["hold"] and "not flat" in mm.hold_of(rows[1])


HOLED = [_poly("p1", 41, 5, 30, 20, 70, 60, 12.0, hole=(42, 30, 58, 50)), _poly("p2", 42, 5, 80, 20, 100, 42, 16.76)]


def test_a_hole_in_the_source_reaches_the_row_and_holds_it():
    with tempfile.TemporaryDirectory() as d:
        rows, why = mm.expected_rows(Path(d), _write_tables(Path(d), HOLED))
    assert why == [] and len(rows[0]["footprint_holes_lonlat"]) == 1 and len(rows[0]["footprint_holes_lonlat"][0]) == 4
    assert "footprint_holes_lonlat" not in rows[1] and "hold" not in rows[0]              # no audit hold: the hole itself holds it
    h = mm.hold_of(mm.check_row(rows[0])[1])
    assert "has 1 hole" in h and "cannot build yet" in h and "roof the hole over" in h and mm.hold_of(mm.check_row(rows[1])[1]) is None
    assert "footprint_holes_lonlat" not in mm.author_row(rows[0], 1580.0)[1]              # the author's row never carries it
    # a hole is neither dropped nor redrawn in the rows
    for mut, needle in ((lambda r: r[0].pop("footprint_holes_lonlat"), "1 in the tables"),
                        (lambda r: r[0]["footprint_holes_lonlat"][0].pop(), "holes are not the source's"),
                        (lambda r: r[1].update(footprint_holes_lonlat=r[0]["footprint_holes_lonlat"]), "row p2: its footprint's holes")):
        raw = json.loads(json.dumps(rows))
        mut(raw)
        assert any(needle in w for w in mm.compare_rows(raw, rows)), needle
    for bad in ([], "ring", [[[0, 0], [1, 1]]], [[["a", 0], [1, 1], [2, 0]]], [[[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]]], None):
        why, row = mm.check_row(dict(rows[1], footprint_holes_lonlat=bad))
        assert row is None and ("footprint_holes_lonlat" in why or "a hole of its footprint" in why), bad


def test_a_holed_polygon_is_not_built_unless_its_hole_is_accepted():
    rep = _run(HOLED)
    by = {r["key"]: r for r in rep["rows"]}
    assert rep["verdict"] == "PASS" and by["p1"]["held_not_built"] is True and "has 1 hole" in by["p1"]["hold"] and by["p2"]["why"] is None
    rep = _run(HOLED, build_held=("p1",))
    assert rep["verdict"] == "FAIL" and "HELD and built anyway" in {r["key"]: r for r in rep["rows"]}["p1"]["why"]
    rep = _run(HOLED, accept={"p1": "the cutout is where tower p9 stands; its own row fills it"})
    assert rep["verdict"] == "PASS" and rep["held_accepted"] == 1 and {r["key"]: r for r in rep["rows"]}["p1"]["iou"] > 0.99


def test_the_plan_and_the_cache_join_on_the_outer_ring():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _write_tables(tmp, TWO)
        c = json.loads((tmp / "source/cache.json").read_text())
        c[1]["geom"][0][0] += 1e-5
        (tmp / "source/cache.json").write_text(json.dumps(c, indent=1) + "\n")
        rows, why = mm.expected_rows(tmp, _pin(tmp, [7, 9]))
        assert [r["key"] for r in rows] == ["a1", "b1"] and len(why) == 1 and "a2 (building 7)" in why[0] and "do not join" in why[0]
        (tmp / "source/cache.json").write_text(json.dumps(c[:1] + c[2:], indent=1) + "\n")
        assert any("no cache row" in w for w in mm.expected_rows(tmp, _pin(tmp, [7, 9]))[1])


def test_a_table_that_is_not_its_pinned_file_is_refused():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        auth = _write_tables(tmp, TWO)
        t = json.loads((tmp / "source/table.json").read_text())
        t[0]["drcog_height_m"] = 30.0
        (tmp / "source/table.json").write_text(json.dumps(t, indent=1) + "\n")
        rows, why = mm.expected_rows(tmp, auth)
        assert rows == [] and len(why) == 1 and "authority.table" in why[0] and "is not the pinned file" in why[0]
        (tmp / "source/audit.json").unlink()
        why = mm.expected_rows(tmp, auth)[1]
        assert any("authority.audit" in w and "is not there" in w for w in why)


def test_a_pin_is_the_same_on_a_windows_checkout():
    with tempfile.TemporaryDirectory() as d:
        lf, crlf = Path(d) / "lf.json", Path(d) / "crlf.json"
        lf.write_bytes(b'[\n {"key": "a1"}\n]\n')
        crlf.write_bytes(b'[\r\n {"key": "a1"}\r\n]\r\n')
        assert mm.sha256_file(lf) == mm.sha256_file(crlf) == hashlib.sha256(lf.read_bytes()).hexdigest()


def test_the_tables_join_on_key_and_building_or_not_at_all():
    def audit_of(mut):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _write_tables(tmp, TWO)
            a = json.loads((tmp / "source/audit.json").read_text())
            mut(a["rows"])
            (tmp / "source/audit.json").write_text(json.dumps(a, indent=1) + "\n")
            return mm.expected_rows(tmp, _pin(tmp, [7, 9]))
    rows, why = audit_of(lambda r: r["a2"].update(building_id=8))
    assert [x["key"] for x in rows] == ["a1", "b1"] and len(why) == 1 and "a2" in why[0] and "do not join" in why[0] and "building 8" in why[0]
    rows, why = audit_of(lambda r: r["a1"].update(stereo_height_m=18.0))
    assert len(why) == 1 and "a1" in why[0] and "18.0" in why[0] and "do not join" in why[0]
    with tempfile.TemporaryDirectory() as d:                    # a roofprint with no footprint cannot be a row at all
        why = mm.expected_rows(Path(d), _write_tables(Path(d), [TWO[0], dict(TWO[1], in_plan=False), TWO[2]]))[1]
        assert len(why) == 1 and "a2 (building 7): no footprint" in why[0]
    with tempfile.TemporaryDirectory() as d:                    # a key twice in a table
        tmp = Path(d)
        _write_tables(tmp, TWO)
        t = json.loads((tmp / "source/table.json").read_text())
        (tmp / "source/table.json").write_text(json.dumps(t + [t[0]], indent=1) + "\n")
        assert any("authority.table: 'a1' is there twice" in w for w in mm.expected_rows(tmp, _pin(tmp, [7, 9]))[1])


def _expected(polys=TWO):
    with tempfile.TemporaryDirectory() as d:
        rows, why = mm.expected_rows(Path(d), _write_tables(Path(d), polys))
    assert why == []
    return rows


def _differs(mut, *needles):
    exp = _expected()
    raw = json.loads(json.dumps(exp))
    res = mut(raw)
    raw = res if isinstance(res, list) and res and isinstance(res[0], dict) else raw      # a mutation in place returns no rows
    out = mm.compare_rows(raw, exp)
    assert out and any(all(n in w for n in needles) for w in out), (needles, out)
    return out


def test_a_row_that_is_not_the_tables_is_refused_field_by_field():
    assert mm.compare_rows(json.loads(json.dumps(_expected())), _expected()) == []
    assert mm.compare_rows([dict(r, _note="seen on the aerial") for r in _expected()], _expected()) == []     # notes are not compared
    _differs(lambda r: r[0].update(building=8), "row a1: building 8", "the tables say 7")
    _differs(lambda r: r[0]["footprint_lonlat"][1].__setitem__(0, r[0]["footprint_lonlat"][1][0] + 1e-5), "row a1", "footprint is not the plan's")
    _differs(lambda r: r[0]["footprint_lonlat"].pop(), "row a1", "3 points against 4")
    _differs(lambda r: r[0].update(wall_h_m=17.76), "row a1: its height is 17.76", "16.76")
    _differs(lambda r: r[0].update(ground_navd88_m=1600.0), "row a1: its ground is 1600.0")
    _differs(lambda r: r[0].update(roof="white"), "row a1: its roof colour class")
    _differs(lambda r: r[2].update(roof_form="flat"), "row b1: its measured roof form is 'flat'", "'mixed/unresolved'")
    _differs(lambda r: r[0].update(roof_rim_m=0.4), "row a1: its measured rim")
    _differs(lambda r: r[2].pop("hold"), "row b1: its hold is not the tables'", "neither dropped nor reworded")
    _differs(lambda r: r[2].update(hold="roof form unresolved (fine)"), "row b1: its hold is not the tables'")
    _differs(lambda r: r[0].update(hold="made up"), "row a1: its hold is not the tables'")
    _differs(lambda r: r[0].update(source=r[0]["source"].replace("roofprint 11", "roofprint 13")), "row a1: its source line is not the tables'")
    _differs(lambda r: r[0].update(roof_form_source="looks flat to me"), "row a1: its roof-form source line")
    assert mm.compare_rows({"a1": 1}, _expected()) == ["the rows file is a list of rows"]


def test_a_missing_an_extra_and_a_double_row_are_each_refused():
    _differs(lambda r: r[:2], "roofprint b1 of building 9 is not in the rows", "built or held", "roof form unresolved")
    _differs(lambda r: r[1:], "roofprint a1 of building 7 is not in the rows")
    _differs(lambda r: r + [dict(r[0])], "row 'a1' is there twice")
    _differs(lambda r: r + [dict(r[0], key="zz9")], "row zz9", "is not a roofprint of the declared buildings [7, 9]")
    out = _differs(lambda r: [dict(r[0], key="a9")] + r[1:], "row a9", "not a roofprint of the declared buildings")
    assert any("roofprint a1 of building 7 is not in the rows" in w for w in out)             # a renamed row is both


# --- plane geometry -----------------------------------------------------------------------------------------------------

def test_the_projection_is_the_authors():
    from scripts.geometry.projection import _meters_per_degree
    for lat in (39.7401, 32.8, 42.6, 0.0):
        assert mm.meters_per_degree(lat) == _meters_per_degree(lat)
    x, y = mm.to_xy(ORIGIN)((-104.9840, 39.7402))
    assert abs(x - 0.0009 * mm.meters_per_degree(39.7401)[0]) < 1e-9 and abs(y - 0.0001 * mm.meters_per_degree(39.7401)[1]) < 1e-9


def test_scanline_overlap_of_a_square_with_itself_and_with_a_moved_one():
    sq = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    tris = [[sq[0], sq[1], sq[2]], [sq[0], sq[2], sq[3]]]
    a, b, both = mm.overlap(sq, tris)
    assert abs(a - 100.0) < 0.6 and abs(b - 100.0) < 0.6 and abs(both - 100.0) < 0.6
    assert mm.iou(sq, tris) > 0.999
    assert mm.iou(sq, tris + tris) > 0.999                       # a roof exported twice counts once
    moved = [[(x + 1.0, y) for x, y in t] for t in tris]
    assert abs(mm.iou(sq, moved) - 90.0 / 110.0) < 0.005
    assert mm.iou(sq, [[(50.0, 50.0), (51.0, 50.0), (51.0, 51.0)]]) == 0.0
    assert mm.iou(sq, []) == 0.0
    assert abs(mm.ring_area(sq) - 100.0) < 1e-9 and abs(mm.ring_area(list(reversed(sq))) - 100.0) < 1e-9


def test_scanline_overlap_follows_a_recess():
    u = [(0, 0), (9, 0), (9, 9), (6, 9), (6, 3), (3, 3), (3, 9), (0, 9)]        # a U: two wings round a recess, 63 m2
    a, _b, _both = mm.overlap(u, [])
    assert abs(a - 63.0) < 0.5
    box = [[(0, 0), (9, 0), (9, 9)], [(0, 0), (9, 9), (0, 9)]]                 # the recess roofed over: 81 m2
    assert abs(mm.iou(u, box) - 63.0 / 81.0) < 0.01
    assert mm.in_ring(u, 1.0, 8.0) and not mm.in_ring(u, 4.5, 8.0)


# --- the gate on a built scene ------------------------------------------------------------------------------------------

def test_the_gate_passes_a_building_stood_as_measured():
    rep = _run()
    assert rep["verdict"] == "PASS" and rep["measured_rows"] == 1 and rep["failed_rows"] == 0 and rep["refused_rows"] == []
    r = rep["rows"][0]
    assert r["iou"] > 0.99 and abs(r["roof_err_m"]) < 1e-6 and r["on_road"] == 0 and r["on_kerb"] == 0 and r["why"] is None
    assert r["walls_cover"] == 1.0 and r["collider_cover"] == 1.0 and r["collider_required"] is True and r["lap_m"] == 20.0
    assert rep["extra_roofs"] == 0 and rep["extra_roofs_gated"] is True and rep["colliders_required"] == 1


def test_the_gate_fails_a_roof_at_the_wrong_height():
    assert _run(roof_dz=gate.ROOF_TOL_M - 0.05)["verdict"] == "PASS"
    for dz in (gate.ROOF_TOL_M + 0.05, -0.8, 3.0):
        rep = _run(roof_dz=dz)
        assert rep["verdict"] == "FAIL" and "off its measured elevation" in rep["rows"][0]["why"], dz
        assert abs(rep["rows"][0]["roof_err_m"] - dz) < 1e-6


def test_the_gate_fails_a_building_stood_somewhere_else():
    rep = _run(shift=1.5)
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["iou"] < gate.IOU_MIN and "IoU" in rep["rows"][0]["why"]
    rep = _run(shift=150.0)
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["iou"] == 0.0 and rep["rows"][0]["why"] == "no built roof over its outline"


def test_the_gate_fails_a_wall_on_the_road():
    rep = _run(wall_on_road=True)
    assert rep["verdict"] == "FAIL" and rep["on_road"] > 0 and "on the road" in rep["rows"][0]["why"]


def test_an_extra_roof_fails_only_where_every_group_is_measured():
    rep = _run(extra_roof=True)
    assert rep["verdict"] == "FAIL" and rep["extra_roofs"] == 1 and rep["extra_roofs_gated"] is True
    rep = _run(extra_roof=True, other_group=True)
    assert rep["verdict"] == "PASS" and rep["extra_roofs"] == 1 and rep["extra_roofs_gated"] is False


def test_the_gate_judges_nothing_where_no_group_is_measured():
    with tempfile.TemporaryDirectory() as d:
        proj = _project(Path(d), measured=False)
        rep = gate.run(proj)
        assert rep["verdict"] == "NOT ASKED" and rep["rows"] == []
        assert gate.main([str(proj)]) == 0
        (proj / "track.config.json").write_text(json.dumps({"name": "no scenery at all"}))
        assert gate.run(proj)["verdict"] == "NOT ASKED"


def test_the_gate_writes_its_report_and_exits_1_on_a_refusal():
    with tempfile.TemporaryDirectory() as d:
        proj = _project(Path(d), rows=lambda r: [dict(r[0], wall_h_m="12")])
        out = proj / "data" / "building_gate.json"
        assert gate.main([str(proj), "--json", str(out)]) == 1
        rep = json.loads(out.read_text())
        assert rep["verdict"] == "FAIL" and any("row a1: its height is '12'" in w for w in rep["refused_rows"])
        assert rep["rows"][0]["key"] == "a1" and rep["rows"][0]["why"] is None            # the BUILT scene is the tables', and right


def test_a_measured_group_without_an_authority_is_refused_by_the_gate():
    with tempfile.TemporaryDirectory() as d:
        proj = _project(Path(d))
        cfg = json.loads((proj / "track.config.json").read_text())
        del cfg["scenery"]["bespoke"]["blocks"][0]["authority"]
        (proj / "track.config.json").write_text(json.dumps(cfg))
        assert _refused(gate.run(proj), "names its \"authority\"")


def test_the_gate_refuses_a_table_changed_without_its_pin():
    with tempfile.TemporaryDirectory() as d:
        proj = _project(Path(d))
        t = json.loads((proj / "source/table.json").read_text())
        t[0]["drcog_height_m"] = 12.0
        (proj / "source/table.json").write_text(json.dumps(t, indent=1) + "\n")
        assert _refused(gate.run(proj), "authority.table", "is not the pinned file")


# --- PLAYBOX Codex's four controls (2026-12-03): each passed the first gate, each must fail ------------------------------

def test_the_block_as_it_should_be_passes():
    rep = _run(TWO)
    assert rep["verdict"] == "PASS" and rep["refused_rows"] == [] and rep["measured_rows"] == 3 and rep["held_not_built"] == 1
    assert [r["key"] for r in rep["rows"]] == ["a1", "a2", "b1"] and rep["colliders_required"] == 2 and rep["collider_cover_min"] == 1.0


def test_control_1_a_rows_source_id_changed_fails():
    # its key (the roofprint id)
    rep = _run(TWO, rows=lambda r: [dict(r[0], key="a7")] + r[1:])
    assert _refused(rep, "row a7", "is not a roofprint of the declared buildings") and _refused(rep, "roofprint a1 of building 7 is not in the rows")
    # its building id
    assert _refused(_run(TWO, rows=lambda r: [dict(r[0], building=8)] + r[1:]), "row a1: building 8", "the tables say 7")
    # the ids written in its source line
    renamed = lambda r: [dict(r[0], source=r[0]["source"].replace("roofprint 11 of building 7", "roofprint 99 of building 7"))] + r[1:]
    assert _refused(_run(TWO, rows=renamed), "row a1: its source line is not the tables'")
    # and one polygon passed off under its neighbour's outline
    assert _refused(_run(TWO, rows=lambda r: [dict(r[0], footprint_lonlat=r[1]["footprint_lonlat"])] + r[1:]), "row a1", "footprint is not the plan's")


def test_control_2_a_held_row_missing_from_the_rows_fails():
    rep = _run(TWO, rows=lambda r: r[:2])
    assert _refused(rep, "roofprint b1 of building 9 is not in the rows", "built or held", "roof form unresolved")
    # the scene is still judged against the TABLES' rows: the held polygon is known, and known unbuilt
    assert [r["key"] for r in rep["rows"]] == ["a1", "a2", "b1"] and rep["held_not_built"] == 1
    # and a hold dropped from a row that stays, or reworded, fails the same way
    assert _refused(_run(TWO, rows=lambda r: r[:2] + [{k: v for k, v in r[2].items() if k != "hold"}]), "row b1: its hold is not the tables'")
    assert _refused(_run(TWO, rows=lambda r: r[:2] + [dict(r[2], hold="fine")]), "row b1: its hold is not the tables'")


def test_control_3_a_duplicate_row_fails():
    assert _refused(_run(TWO, rows=lambda r: r + [dict(r[0])]), "row 'a1' is there twice")
    assert _refused(_run(TWO, rows=lambda r: [r[0], r[0], r[1], r[2]]), "row 'a1' is there twice")


def test_control_4_a_missing_collider_fails_for_the_building_that_lacks_it():
    rep = _run(TWO, no_collider=("a1", "a2"))                              # the whole collider group gone
    by = {r["key"]: r for r in rep["rows"]}
    assert rep["verdict"] == "FAIL" and rep["failed_rows"] == 2 and rep["collider_cover_min"] == 0.0
    for k in ("a1", "a2"):
        assert by[k]["collider_cover"] == 0.0 and "its collider stands round 0% of its outline" in by[k]["why"] and "drive through" in by[k]["why"]
    rep = _run(TWO, no_collider=("a2",))                                   # one building's collider is not another's
    by = {r["key"]: r for r in rep["rows"]}
    assert rep["verdict"] == "FAIL" and rep["failed_rows"] == 1 and by["a1"]["why"] is None and by["a1"]["collider_cover"] == 1.0
    # a2 shares its west wall with a1 at another height: a1's collider there is not a2's
    assert by["a2"]["collider_cover"] == 0.0 and "its collider stands round 0%" in by["a2"]["why"]


def test_control_5_a_collider_raised_off_the_ground_fails():
    """PLAYBOX's fifth control (bridge request 107): every collider vertex below a height raised to it, the tops left in
    place. The skirt then starts 2.84 m over its ground and a car drives under the wall. Its top still runs round the
    whole outline at roof level and there is ground under every sample, which is all the gate read before."""
    rep = _run(ONE, collider_from=28.0 + 2.84)
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL"
    assert row["collider_cover"] == 1.0 and row["collider_no_ground"] == 0, "the two readings that passed it are unchanged"
    assert row["collider_car_hits"] == [[0, row["collider_samples"]]] * 2 and row["collider_at_car_height"] == [0.0, 0.0]
    assert "its collider is there at ground + 0.5 m on 0 of" in row["why"] and "at ground + 1.2 m on 0 of" in row["why"]
    assert "a car would pass under or through it" in row["why"]
    assert row["walls_at_car_height"] == [1.0, 1.0], "the visible wall still reaches the ground"
    # the block as it should be: the collider is there at both heights on every sample
    good = _run(ONE)["rows"][0]
    assert good["collider_at_car_height"] == [1.0, 1.0] and good["walls_at_car_height"] == [1.0, 1.0] and good["why"] is None
    assert gate.CAR_HEIGHTS_M == (0.50, 1.20)
    # nothing of the collider is there at car height: the run is the whole outline, and the message says so in one line
    assert "the collider of a1 is missing at car height (ground + 0.5 m) along the whole of its outline, all 4 faces, 84.00 m" in row["why"]
    assert row["collider_gap_max_m"] == 84.0 and "round the corner" not in row["why"]
    # raised only past the lower height: a car's bumper passes under, its roof would not
    half = _run(ONE, collider_from=28.0 + 0.9)["rows"][0]
    assert half["collider_at_car_height"] == [0.0, 1.0] and "a car would pass under or through it" in half["why"]


def test_a_gap_at_car_height_on_one_face_only_fails_for_the_collider_and_for_the_wall():
    # ONE is 20 m by 22 m: its south face is 20 of 84 m of outline. A band missing there between 0.3 m and 1.0 m over the
    # ground: nothing at 0.5 m on that face, everything at 1.2 m
    rep = _run(ONE, gap={"mesh": "collider", "face": 0, "band": (28.3, 29.0)})
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and row["collider_cover"] == 1.0
    hit, n = row["collider_car_hits"][0]
    assert n == row["collider_samples"] and 0.74 < hit / n < 0.78, (hit, n)          # the other three faces: 64 of 84 m
    assert row["collider_car_hits"][1] == [n, n]
    assert f"its collider is there at ground + 0.5 m on {hit} of {n} samples" in row["why"]
    assert "a car would pass under or through it" in row["why"] and "its walls are there" not in row["why"]
    # the same band missing from the visible wall of that face: the collider is whole, the wall is not
    rep = _run(ONE, gap={"mesh": "wall", "face": 0, "band": (28.3, 29.0)})
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and row["walls_cover"] == 1.0 and row["collider_at_car_height"] == [1.0, 1.0]
    hit, n = row["walls_car_hits"][0]
    assert 0.74 < hit / n < 0.78 and row["walls_car_hits"][1] == [n, n]
    assert f"its walls are there at ground + 0.5 m on {hit} of {n} samples" in row["why"]
    assert "the wall floats over its ground or has a gap at car height" in row["why"] and "its collider is there" not in row["why"]
    # a gap above both heights (1.5 m to 2.5 m) is not this check's: a car neither passes under nor through at its height
    assert _run(ONE, gap={"mesh": "collider", "face": 0, "band": (29.5, 30.5)})["rows"][0]["collider_at_car_height"] == [1.0, 1.0]


def test_a_wall_that_floats_over_its_ground_fails():
    rep = _run(ONE, wall_from=28.0 + 2.0)
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and row["walls_cover"] == 1.0 and row["walls_at_car_height"] == [0.0, 0.0]
    assert "its walls are there at ground + 0.5 m on 0 of" in row["why"] and "the wall floats over its ground" in row["why"]
    assert row["collider_at_car_height"] == [1.0, 1.0]


def test_a_far_building_with_no_ground_under_it_is_not_judged_at_car_height():
    # past the built ground (the ground stops at N 60; the building stands from N 90): no collider is required 90 m from
    # the lap, there is no ground to measure a car height from, and the wall is not judged there
    rep = _run([_poly("a1", 11, 7, 80, 90, 100, 112, 16.76)], no_collider=("a1",))
    row = rep["rows"][0]
    assert rep["verdict"] == "PASS" and row["collider_required"] is False
    assert row["walls_car_hits"] == [[0, 0], [0, 0]] and row["walls_at_car_height"] == [None, None]
    assert "collider_at_car_height" not in row


LONG = [_poly("a1", 11, 7, 20, 20, 120, 42, 16.76)]        # 100 m by 22 m: 244 m of outline, its south face 100 m long


def test_control_6_a_car_sized_opening_in_one_collider_face_of_a_long_outline_fails():
    """PLAYBOX's sixth control (bridge request 118): a 2.60 m clear opening at the middle of one long face, in the collider
    only, the walls and the tops intact. 2.6 m of 244 m is 1.1 % of the outline, so the collider is still there on more than
    98 % of the samples at car height and the share passes: a share cannot say where the missing part is. The run does."""
    rep = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 48.7, "to": 51.3}])
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL"
    assert all(v >= gate.WALL_COVER_MIN for v in row["collider_at_car_height"]), "the share alone passes it, as PLAYBOX found"
    assert row["collider_cover"] == 1.0 and row["collider_no_ground"] == 0 and row["walls_gap_max_m"] == 0.0
    g = row["collider_gaps"][0]
    assert 2.45 <= g["length_m"] <= 2.60 and row["collider_gap_max_m"] == g["length_m"]      # read up to 0.1 m short
    # where: the cut is 48.7 to 51.3 m along the COLLIDER's own face, which starts 0.03 m in from the outline's corner
    assert g["face"] == 0 and g["faces"] == [0] and g["face_m"] == 100.0 and 48.7 <= g["from_m"] <= 48.85 and 51.2 <= g["to_m"] <= 51.35
    assert abs(g["centre_en"][0] - 70.03) <= 0.06 and abs(g["centre_en"][1] - 20.0) <= 0.01
    # the message names the building, the face, the run's length and where it is
    for needle in ("the collider of a1 is missing at car height (ground + 0.5 m)", f"along {g['length_m']:.2f} m of its outline",
                   "face 0 (100.00 m long)", f"from {g['from_m']:.2f} m to {g['to_m']:.2f} m along it",
                   f"centred at E {g['centre_en'][0]:.2f}, N {g['centre_en'][1]:.2f}", "a car could enter the building there"):
        assert needle in row["why"], needle
    assert "the wall of a1" not in row["why"]
    # both heights are open: the opening runs from under the ground to 4.5 m over it
    assert {x["height_m"] for x in row["collider_gaps"]} == {0.5, 1.2}
    # the long block as it should be: nothing missing anywhere, at either height, from either mesh
    good = _run(LONG)["rows"][0]
    assert good["collider_gap_max_m"] == 0.0 and good["walls_gap_max_m"] == 0.0 and good["collider_gaps"] == [] and good["why"] is None
    assert (gate.GAP_MAX_M, gate.GAP_STEP_M, gate.GAP_TOL_M) == (0.10, 0.025, 0.05)


def test_an_opening_just_over_the_bound_fails_and_one_just_under_passes():
    """the bound is on the run READ missing, 0.10 m; an opening reads up to 0.1 m shorter than it is (a sample within 0.05 m
    of its end still finds the mesh). So a tyre's width fails and half of one passes."""
    over = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 50.0, "to": 50.26}])
    assert over["verdict"] == "FAIL" and 0.125 <= over["rows"][0]["collider_gap_max_m"] <= 0.26
    assert "the collider of a1 is missing at car height" in over["rows"][0]["why"]
    under = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 50.0, "to": 50.14}])
    assert under["verdict"] == "PASS" and under["rows"][0]["collider_gap_max_m"] <= gate.GAP_MAX_M
    assert under["rows"][0]["why"] is None
    # an opening that ends below a car (0.3 m high: a drain, not a door) is nobody's gap
    low = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 48.7, "to": 51.3, "top": 28.3}])
    assert low["verdict"] == "PASS" and low["rows"][0]["collider_gap_max_m"] == 0.0
    # one that a bumper passes under and a roof would not (to 0.9 m) is open at the lower height only
    half = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 48.7, "to": 51.3, "top": 28.9}])
    assert half["verdict"] == "FAIL" and {x["height_m"] for x in half["rows"][0]["collider_gaps"]} == {0.5}


def test_a_doorway_in_the_wall_only_is_judged_by_the_walls_own_rule():
    """measured massing stands closed prisms: no doors, no passages. A doorway-sized opening in the visible wall (0.9 m wide,
    2.1 m high) is a hole in the building to the eye, by the same bound, though the collider behind it is whole."""
    rep = _run(LONG, openings=[{"mesh": "wall", "face": 0, "from": 30.0, "to": 30.9, "top": 28.0 + 2.1}])
    row = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and row["collider_gap_max_m"] == 0.0 and row["collider_at_car_height"] == [1.0, 1.0]
    assert all(v >= gate.WALL_COVER_MIN for v in row["walls_at_car_height"]), "0.9 m of 244 m: the share passes"
    g = row["walls_gaps"][0]
    assert 0.75 <= g["length_m"] <= 0.90 and g["face"] == 0 and 30.0 <= g["from_m"] <= 30.1 and 30.8 <= g["to_m"] <= 30.9
    assert "the wall of a1 is missing at car height" in row["why"] and "face 0 (100.00 m long)" in row["why"]
    assert "an opening in the wall, where measured massing has none" in row["why"]
    assert "the collider of a1" not in row["why"] and "a car could enter" not in row["why"]


def test_an_opening_round_a_corner_is_one_run_given_to_the_face_that_holds_most_of_it():
    # the last 0.5 m of the south face and the first 0.3 m of the east face of the collider: one opening, round the corner
    rep = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 99.5, "to": 100.0}, {"mesh": "collider", "face": 1, "from": 0.0, "to": 0.3}])
    row = rep["rows"][0]
    g = row["collider_gaps"][0]
    assert rep["verdict"] == "FAIL" and g["faces"] == [0, 1] and g["face"] == 0 and 0.6 <= g["length_m"] <= 0.8
    assert "and round the corner onto face 1" in row["why"] and "face 0 (100.00 m long)" in row["why"]
    # an opening that takes in three other faces names them: here all of the east, north and west faces and both ends of
    # the south one, given to the north face (the longest part)
    wide = _run(LONG, openings=[{"mesh": "collider", "face": 0, "from": 60.0, "to": 100.0}] + [
        {"mesh": "collider", "face": f, "from": 0.0, "to": 1000.0} for f in (1, 2, 3)] + [{"mesh": "collider", "face": 0, "from": 0.0, "to": 10.0}])
    g = wide["rows"][0]["collider_gaps"][0]
    assert g["faces"] == [0, 1, 2, 3] and g["face"] == 2 and g["length_m"] < g["outline_m"] == 244.0
    assert "and round the corner onto face 0, 1, 3" in wide["rows"][0]["why"]
    # past three they are counted, not listed (a roofprint has 150 faces), and a mesh missing everywhere is said in one line
    rec = dict(g, faces=list(range(9)), face=4)
    assert "and round the corners onto 8 more faces, centred at" in gate.gap_said("a1", "collider", rec)
    assert gate.gap_said("a1", "wall", dict(rec, length_m=244.0)).startswith(
        "the wall of a1 is missing at car height (ground + 0.5 m) along the whole of its outline, all 9 faces, 244.00 m (the longest")


def test_every_face_is_walked_on_its_own_in_parts_no_longer_than_the_step():
    ring = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.06), (0.0, 0.06)]
    s = gate.face_samples(ring, 0.025)
    assert [sum(1 for f, *_ in s if f == k) for k in range(4)] == [40, 3, 40, 3]
    assert abs(sum(ln for _f, _d, ln, _x, _z in s) - 2.12) < 1e-9, "the parts are the outline, metre for metre"
    assert all(ln <= 0.025 + 1e-9 for _f, _d, ln, _x, _z in s)
    f, d, ln, x, z = s[0]
    assert (f, round(d, 4), round(ln, 4), round(x, 4), round(z, 4)) == (0, 0.0125, 0.025, 0.0125, 0.0)


def test_equal_neighbours_share_only_the_wall_they_share():
    """two buildings of ONE height share a wall: the neighbour's collider stands on that wall and nowhere else of this
    outline, which is not enough"""
    twins = [_poly("a1", 11, 7, 80, 20, 100, 42, 16.76), _poly("a2", 12, 8, 100, 20, 118, 42, 16.76)]
    assert _run(twins)["verdict"] == "PASS"
    rep = _run(twins, no_collider=("a2",))
    r = {x["key"]: x for x in rep["rows"]}["a2"]
    assert rep["verdict"] == "FAIL" and 0.2 < r["collider_cover"] < 0.35 and "its collider stands round" in r["why"]


def test_missing_walls_fail_and_a_far_building_needs_no_collider():
    rep = _run(no_walls=("a1",))
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["walls_cover"] == 0.0 and "its walls stand round 0% of its outline" in rep["rows"][0]["why"]
    rep = _run(no_collider=("a1",), lap_n=-60.0)                           # 80 m from the lap: not required, and said
    r = rep["rows"][0]
    assert rep["verdict"] == "PASS" and r["collider_required"] is False and r["collider_cover"] == 0.0 and r["lap_m"] == 80.0
    assert rep["colliders_required"] == 0 and rep["collider_cover_min"] is None


def test_a_collider_stands_on_ground_the_config_allows():
    rep = _run()
    r = rep["rows"][0]
    assert r["collider_samples"] in (168, 169) and r["collider_no_ground"] == 0 and r["collider_ground_over_8m"] == 0    # 84 m of outline
    assert abs(r["collider_ground_edge_max_m"] - math.hypot(5, 5)) < 1e-3 and r["collider_tri_m"] == mm.COLLIDER_TRI_M
    # a 10 m ground grid (14.14 m diagonals) under the default 8 m: the collider is over ground the config does not allow
    rep = _run(ground_cell=10.0)
    assert rep["verdict"] == "FAIL" and "past the group's collider_tri_m 8 m" in rep["rows"][0]["why"]
    assert rep["rows"][0]["collider_ground_over_8m"] > 0 and abs(rep["rows"][0]["collider_ground_edge_max_m"] - math.hypot(10, 10)) < 1e-3
    # the same ground with the group's own allowance, as High Plains and Denver declare it
    rep = _run(ground_cell=10.0, collider_tri_m=14.5)
    assert rep["verdict"] == "PASS" and rep["rows"][0]["collider_tri_m"] == 14.5 and rep["collider_ground_over_8m"] > 0
    # ground that stops short of the building: a collider over nothing
    rep = _run(ground_box=(0, 0, 90, 70))
    r = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and r["collider_no_ground"] > 0 and "no built ground under" in r["why"]


def test_the_colliders_default_allowance_is_the_authors():
    src = (ROOT / "tools" / "author_bespoke_blend.py").read_text(encoding="utf-8")
    assert f"COLLIDER_TRI_M = {mm.COLLIDER_TRI_M}" in src and 'Batcher(col, "1WALL_TILTUP")' in src and mm.COLLIDER_ROW == "1WALL_TILTUP"


def test_arc_samples_are_evenly_spaced_round_the_outline():
    sq = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    pts = mm.arc_samples(sq, 0.5)
    assert len(pts) == 80 and pts[0] == (0.0, 0.0) and abs(pts[20][0] - 10.0) < 1e-9 and abs(pts[20][1]) < 1e-9
    assert len(mm.arc_samples(sq, 0.3)) == math.ceil(40 / 0.3) and len(mm.arc_samples([(0, 0), (0.1, 0), (0.1, 0.1)], 0.5)) == 1
    # Denver's three built outlines: PLAYBOX Codex's independent check walked 131, 345 and 390 half-metre samples (866)
    rows = json.loads((DENVER / "source/bespoke/buildings.pilot.json").read_text(encoding="utf-8"))
    xy = mm.to_xy(ORIGIN)
    assert [len(mm.arc_samples([xy(q) for q in r["footprint_lonlat"]], 0.5)) for r in rows[:3]] == [131, 345, 390]


# --- holds on a built scene ---------------------------------------------------------------------------------------------

def test_a_held_row_left_unbuilt_passes_and_is_said():
    for over in ({"hold": "lidar high: possible canopy"}, {"form": "pitched"}, {"rim": 0.4}, {"verdict": "lidar low"},
                 {"held": "over the road"}, {"post_2020": True}, {"in_audit": False}):
        rep = _run([dict(ONE[0], **over)])
        r = rep["rows"][0]
        assert rep["verdict"] == "PASS" and rep["held_not_built"] == 1 and rep["failed_rows"] == 0, (over, rep["refused_rows"])
        assert r["held_not_built"] is True and r["why"] is None and r["hold"] and r["hold_accepted_because"] is None
        assert rep["extra_roofs"] == 0 and rep["iou_min"] is None


def test_a_held_row_built_without_an_accepted_reason_fails():
    rep = _run([dict(ONE[0], hold="lidar high: possible canopy")], build_held=("a1",))
    r = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and rep["held_not_built"] == 0 and rep["failed_rows"] == 1
    assert "HELD and built anyway" in r["why"] and "possible canopy" in r["why"]
    rep = _run([dict(ONE[0], form="multi-facet pitched")], build_held=("a1",))
    assert rep["verdict"] == "FAIL" and "not flat" in rep["rows"][0]["why"]


def test_a_held_row_the_config_accepts_is_built_and_judged():
    held = [dict(ONE[0], hold="lidar low: a later storey")]
    rep = _run(held, accept={"a1": "Kevin looked at the 2026 photograph: the storey is there"})
    r = rep["rows"][0]
    assert rep["verdict"] == "PASS" and rep["held_accepted"] == 1 and rep["held_not_built"] == 0
    assert r["iou"] > 0.99 and r["hold"] == "the test audit: lidar low: a later storey" and "Kevin looked" in r["hold_accepted_because"]
    assert r["collider_cover"] == 1.0 and r["walls_cover"] == 1.0
    # accepted, it must then BE built, and right: an accepted row that is missing fails like any other
    rep = _run(held, accept={"a1": "looked at"}, unbuilt=("a1",))
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["why"] == "no built roof over its outline"


def test_the_gate_refuses_an_acceptance_that_accepts_nothing():
    assert _refused(_run(accept={"a1": "it is fine"}), "which is not held")
    assert _refused(_run(accept={"a1": ""}), "gives no reason")


def test_a_podiums_roof_under_a_held_tower_is_not_the_tower_built():
    """the held row is the tower; the podium's outer ring is roofed over under it at ANOTHER height: nothing fails"""
    polys = [_poly("podium", 1, 7, 60, 20, 100, 50, 9.0), _poly("tower", 2, 7, 72, 28, 88, 42, 120.0, hold="lidar high: a crown")]
    rep = _run(polys)
    by = {r["key"]: r for r in rep["rows"]}
    assert rep["verdict"] == "PASS", rep["rows"]
    assert by["tower"]["held_not_built"] is True and by["podium"]["iou"] > 0.99 and rep["held_not_built"] == 1


def test_a_tower_inside_its_podiums_outline_is_not_the_podiums_roof():
    """DRCOG's tiers: the cache keeps a podium's OUTER ring, so its roof runs under the tower standing inside it"""
    rep = _run([_poly("podium", 1, 7, 60, 20, 100, 50, 9.0), _poly("tower", 2, 7, 72, 28, 88, 42, 120.0)])
    assert rep["verdict"] == "PASS", rep["rows"]
    by = {r["key"]: r for r in rep["rows"]}
    assert by["podium"]["iou"] > 0.99 and abs(by["podium"]["roof_err_m"]) < 1e-6
    assert by["tower"]["iou"] > 0.99 and abs(by["tower"]["roof_err_m"]) < 1e-6
    assert rep["extra_roofs"] == 0 and rep["roof_islands_built"] == 2


def test_two_neighbours_of_one_height_sharing_a_wall_are_each_read():
    """their roofs weld into one island at the shared wall; each row still reads its own half"""
    rep = _run([_poly("west", 1, 7, 60, 20, 80, 50, 15.0), _poly("east", 2, 8, 80, 20, 105, 50, 15.0)])
    assert rep["verdict"] == "PASS" and rep["roof_islands_built"] == 1 and rep["extra_roofs"] == 0
    assert all(r["iou"] > 0.99 and abs(r["roof_err_m"]) < 1e-6 for r in rep["rows"])


# --- the opt-in's reach, and Denver's pilot -----------------------------------------------------------------------------

def test_only_denver_asks_for_measured_massing():
    asked = []
    for cfg in sorted((ROOT / "tracks").glob("*/track.config.json")):
        blocks = ((json.loads(cfg.read_text(encoding="utf-8")).get("scenery") or {}).get("bespoke") or {}).get("blocks") or []
        if any(mm.is_measured(g) for g in blocks):
            asked.append(cfg.parent.name)
    assert asked == ["denver-grand-prix"], asked


def test_the_author_reads_the_key_only_inside_its_guard():
    """Absent the key the blocks body is the old one: every new line sits under ``if measured`` / ``if measured_keys``."""
    for name in ("bpy", "mathutils", "mathutils.bvhtree"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["mathutils"].Vector = object
    sys.modules["mathutils.bvhtree"].BVHTree = object
    spec = importlib.util.spec_from_file_location("author_bespoke_blend_massing", ROOT / "tools" / "author_bespoke_blend.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.massing is mm or mod.massing.ROW == mm.ROW
    src = (ROOT / "tools" / "author_bespoke_blend.py").read_text(encoding="utf-8")
    body = src[src.index("def blocks(col, spec"):src.index("def oriented_box(ring)")]
    uses = [ln for ln in body.splitlines() if "massing." in ln.split("#")[0]]
    guarded = ("measured = massing.is_measured(group)", "why_g = massing.check_group(group)", "massing.expected_rows(proj, group[\"authority\"])",
               "massing.compare_rows(items, expected)", "massing.check_row(b) for b in items", "massing.stale_acceptances(",
               "massing.accepted(group)", "massing.hold_of(row)", "massing.author_rows(b, ORIGIN)", "massing.ROW",
               "massing.COLLIDER_ROW", "massing.neutral_refusals(used | with_collider, ovr0)", "massing.roof_refusals(")
    assert all(any(g in ln for g in guarded) for ln in uses), uses
    assert all(any(g in ln for ln in uses) for g in guarded), uses
    # the first use is the guard itself; nothing of the module is touched before it
    first = body.index("measured = massing.is_measured(group)")
    assert "massing." not in body[:first]
    # a measured row is not declared as a set-in deck to the seat gate (tools/house_seat_check.py reads tiers that share
    # outline points as one deck): every other set-in row still is
    assert 'if r.get("set_in") and not r.get("measured")]' in src


LABEL = "roof audit (PLAYBOX Codex, reissued in the native rings, bridge note 98)"


def test_denvers_block_declares_its_buildings_and_pins_its_tables():
    cfg = json.loads((DENVER / "track.config.json").read_text(encoding="utf-8"))
    # the pilot's group is the first; since 2026-12-03 the whole-confirmed buildings follow it, one measured group per block
    # (tests/tools/test_denver_confirmed_buildings.py)
    groups = [g for g in cfg["scenery"]["bespoke"]["blocks"] if g.get("file") == "source/bespoke/buildings.pilot.json"]
    assert len(groups) == 1 and groups[0] is cfg["scenery"]["bespoke"]["blocks"][0]
    assert groups[0]["measured"] is True and mm.check_group(groups[0]) == []
    auth = groups[0]["authority"]
    assert auth["buildings"] == [173, 96]
    assert [auth[n]["file"] for n in mm.AUTHORITY_TABLES] == ["source/buildings/drcog.table.json", "source/bespoke/buildings.json",
                                                             "source/buildings/drcog.cache.json", "source/buildings/roof_audit.pilot.json"]
    for n in mm.AUTHORITY_TABLES + mm.AUTHORITY_ROOFS:                     # the roof-form tables are pinned too (2026-12-03)
        assert mm.sha256_file(DENVER / auth[n]["file"]) == auth[n]["sha256"], n
    expected, why = mm.expected_rows(DENVER, auth)
    assert why == [] and [(r["key"], r["building"]) for r in expected] == [("drcog188", 173), ("drcog189", 173), ("drcog190", 173), ("drcog103", 96)]
    rows = json.loads((DENVER / groups[0]["file"]).read_text(encoding="utf-8"))
    assert mm.compare_rows(rows, expected) == []
    assert [r["wall_h_m"] for r in rows] == [4.57, 11.58, 16.76, 22.56]
    # building 173's three roofs were MEASURED flat with no rim and are not held; building 96's roof form is unresolved
    # (no single plane holds it): it is held, the config accepts no reason, so it is not built
    checked = [mm.check_row(r)[1] for r in rows]
    assert [r["roof_form"] for r in checked] == ["flat", "flat", "flat", "mixed/unresolved"]
    assert [mm.hold_of(r) is None for r in checked] == [True, True, True, False]
    assert "roof form unresolved" in mm.hold_of(checked[3]) and not any("roof_rim_m" in r for r in checked)
    assert not any("footprint_holes_lonlat" in r for r in rows)                       # none of the pilot's four has a hole
    assert mm.accepted(groups[0]) == {} and mm.stale_acceptances(checked, groups[0]) == []
    # the cache carries the source's holes (they come with the native rings): a block that declared such a building holds it
    held, why = mm.expected_rows(DENVER, dict(auth, buildings=[92]))
    assert why == [] and [len(r.get("footprint_holes_lonlat", [])) for r in held] == [0, 0, 1, 0] and "has 1 hole" in mm.hold_of(held[2])
    for r in rows:
        assert "DRCOG Building Roofprints 2024 (CC BY 3.0): roofprint" in r["source"] and LABEL in r["source"]
        assert LABEL + ", 2020 lidar:" in r["roof_form_source"] and "edge rim:" in r["roof_form_source"]
        # every footprint is DRCOG's native ring in the track frame, and the row says so (the cache's own words)
        assert r["frame"] == {"served_as": "track-frame", "how": "DRCOG native EPSG:6428, no datum shift (drcog.native.provenance.json)"}
    # the audit is PLAYBOX's REISSUE inside the native rings; the first run (9d830940...) read the lidar 1.12 m off
    audit = json.loads((DENVER / "source/buildings/roof_audit.pilot.json").read_text(encoding="utf-8"))
    assert "PLAYBOX Codex" in audit["_whose"] and "REISSUED" in audit["_whose"]
    assert audit["_from"]["sha256"] == "d8e4af89a616b4c1cf21a6e4bc6a79cc4c068fe1dc3689d1b3f6a525aa50eb83"
    assert all(v["verdict"] == "agree" for v in audit["rows"].values())
    assert [audit["rows"][k]["roof_form"] for k in ("drcog188", "drcog189", "drcog190", "drcog103")] == ["flat/low-slope"] * 3 + ["mixed/unresolved"]
    assert all(v["edge_rim"] != "supported raised rim" for v in audit["rows"].values())


def test_denvers_footprints_stand_where_the_native_rings_do_not_where_the_service_put_them():
    """the pilot's rows against the plan's two files: equal to the native cache, and 0.86 m east and 0.71-0.72 m south of
    the as-served rings (which stood 1.12 m off the road)"""
    rows = json.loads((DENVER / "source/bespoke/buildings.pilot.json").read_text(encoding="utf-8"))
    cache = {r["key"]: r for r in json.loads((DENVER / "source/buildings/drcog.cache.json").read_text(encoding="utf-8"))}
    served = {r["key"]: r for r in json.loads((DENVER / "source/buildings/drcog.cache.served.json").read_text(encoding="utf-8"))}
    xy = mm.to_xy(ORIGIN)
    for r in rows:
        assert r["footprint_lonlat"] == cache[r["key"]]["geom"] and r["frame"] == cache[r["key"]]["frame"]
        for p, q in zip(served[r["key"]]["geom"], r["footprint_lonlat"]):
            (e0, n0), (e1, n1) = xy(p), xy(q)
            assert 0.85 < e1 - e0 < 0.88 and -0.73 < n1 - n0 < -0.70, r["key"]


def test_denvers_rows_reproduce_and_each_control_fails_on_them():
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "track"
        for rel in ("track.config.json", "source/bespoke/buildings.pilot.json", "source/bespoke/buildings.json",
                    "source/buildings/drcog.table.json", "source/buildings/drcog.cache.json", "source/buildings/roof_audit.pilot.json",
                    "source/buildings/roof_forms.fronting.json", "source/buildings/roof_forms.compare.json",
                    "source/buildings/measured_notes.json"):
            (t / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(DENVER / rel, t / rel)
        rows_p = t / "source/bespoke/buildings.pilot.json"
        committed = json.loads(rows_p.read_text())
        rows_p.write_text("[]")
        # the maker is told which group (Denver has more than one measured group since 2026-12-03)
        subprocess.run([sys.executable, str(DENVER / "source/buildings/measured_rows.py"), str(t), "source/bespoke/buildings.pilot.json"],
                       check=True, capture_output=True)
        assert json.loads(rows_p.read_text()) == committed
        auth = json.loads((t / "track.config.json").read_text())["scenery"]["bespoke"]["blocks"][0]["authority"]
        expected = mm.expected_rows(t, auth)[0]
        for name, bad, needle in (
                ("a source id changed", [dict(committed[0], key="drcog999")] + committed[1:], "row drcog999"),
                ("a building id changed", [dict(committed[0], building=174)] + committed[1:], "row drcog188: building 174"),
                ("the held row missing", committed[:3], "roofprint drcog103 of building 96 is not in the rows"),
                ("a duplicate row", committed + [committed[0]], "row 'drcog188' is there twice"),
                ("the hold dropped", committed[:3] + [{k: v for k, v in committed[3].items() if k != "hold"}], "row drcog103: its hold is not the tables'")):
            assert any(needle in w for w in mm.compare_rows(bad, expected)), name
        # the maker refuses a block that declares a building with no footprint (the Capitol is held in the plan)
        cfg = json.loads((t / "track.config.json").read_text())
        cfg["scenery"]["bespoke"]["blocks"][0]["authority"]["buildings"] = [173, 334163]
        (t / "track.config.json").write_text(json.dumps(cfg))
        bad = subprocess.run([sys.executable, str(DENVER / "source/buildings/measured_rows.py"), str(t), "source/bespoke/buildings.pilot.json"],
                             capture_output=True, text=True)
        assert bad.returncode != 0 and "no footprint for it in authority.plan" in (bad.stderr + bad.stdout)


def test_denvers_chain_binds_the_neutral_wall_and_runs_the_gates():
    cfg = json.loads((DENVER / "track.config.json").read_text(encoding="utf-8"))
    ovr = {k.upper(): v for k, v in cfg["texture_overrides"].items()}
    assert mm.neutral_refusals({"BUILDING_" + mm.ROW, mm.COLLIDER_ROW}, ovr) == []
    assert mm.roof_refusals({"ROOFTOP_TAN"}, ovr) == []
    ship = json.loads((DENVER / "ship.json").read_text(encoding="utf-8"))
    # every file a measured building wears is named by the track and synced in by the chain: none is left to the engine's set
    for row in ("BUILDING_TILTUP", "1WALL_TILTUP", "ROOFTOP_TAN"):
        for kind, rel in ovr[row].items():
            if not kind.startswith("_"):
                assert rel in ship["sync_in"]["assets"] and (ROOT / rel).exists(), (row, rel)
    assert "bespoke" in ship["steps"]["author"]
    assert "house_seat" in ship["steps"]["gate"] and "buildings_source" in ship["steps"]["gate"]
    auth = cfg["scenery"]["bespoke"]["blocks"][0]["authority"]
    for rel in ["source/bespoke/buildings.pilot.json"] + [auth[n]["file"] for n in mm.AUTHORITY_TABLES + mm.AUTHORITY_ROOFS]:
        assert rel in ship["sync_in"]["required"], rel                    # the author and the gate read them in the workshop
    assert "gate_buildings_source()" in (ROOT / "tools" / "ship_track.sh").read_text(encoding="utf-8")
    assert math.isclose(cfg["scenery"]["bespoke"]["blocks"][0]["collider_tri_m"], 14.5)
