"""Measured massing (2026-12-02, opt-in; Denver Grand Prix first): tools/measured_massing.py's strict rows, the neutral
material's binding, the scanline overlap; tools/building_gate.py on a small built scene; the opt-in's reach (Denver only)
and Denver's own pilot rows. Plain ``test_*`` functions for tests/run_tests.py; bpy and mathutils are stubbed.
"""
from __future__ import annotations

import importlib.util
import json
import math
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


def _row(**over):
    r = {"key": "a1", "building": 7, "footprint_lonlat": [[-104.9840, 39.7402], [-104.9838, 39.7402], [-104.9838, 39.7404],
                                                         [-104.9840, 39.7404]],
         "wall_h_m": 16.76, "ground_navd88_m": 1608.12, "roof": "tan", "source": "a roofprint, 55 ft over its ground",
         "roof_form": "flat", "roof_form_source": "a roof audit: a plane at 1.5 deg, no continuous rim"}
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
    assert not {"roof_form", "roof_form_source", "roof_rim_m", "hold"} & set(row)       # judged before; not the author's keys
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


def test_a_hold_is_accepted_for_a_reason_or_not_at_all():
    assert mm.check_group({"file": "r.json", "measured": True, "accept_holds": {"a1": "the tower's cutout is roofed by its podium"}}) == []
    for acc in (["a1"], "a1", True, 3):
        assert any("accept_holds" in w for w in mm.check_group({"file": "r.json", "measured": True, "accept_holds": acc})), acc
    for why in ("", "  ", None, True, 1):
        out = mm.check_group({"file": "r.json", "measured": True, "accept_holds": {"a1": why}})
        assert len(out) == 1 and "gives no reason" in out[0], why
    assert mm.accepted({"accept_holds": {"a1": "x"}}) == {"a1": "x"} and mm.accepted({}) == {}


def test_an_acceptance_that_accepts_nothing_is_refused():
    rows = [mm.check_row(_row())[1], mm.check_row(_row(key="a2", hold="lidar low"))[1]]
    assert mm.stale_acceptances(rows, {"accept_holds": {"a2": "looked at"}}) == []
    out = mm.stale_acceptances(rows, {"accept_holds": {"a1": "x", "zz": "y", "a2": "looked at"}})
    assert len(out) == 2 and "'a1', which is not held" in out[0] and "'zz', which is not a row" in out[1]
    assert mm.stale_acceptances(rows, {}) == []


# --- the group and the neutral material ---------------------------------------------------------------------------------

def test_measured_is_true_or_refused():
    assert mm.check_group({"file": "rows.json", "measured": True}) == []
    for v in (1, "true", "yes", False, None, {}):
        g = {"file": "rows.json", "measured": v}
        assert mm.is_measured(g) and any("must be true" in w for w in mm.check_group(g)), v
    assert not mm.is_measured({"file": "rows.json", "auto": True})
    assert any("file" in w for w in mm.check_group({"measured": True}))


def test_a_measured_group_takes_no_look():
    for k in mm.GROUP_REFUSED:
        out = mm.check_group({"file": "rows.json", "measured": True, k: 1})
        assert len(out) == 1 and k in out[0] and "not a measurement" in out[0]
    assert mm.check_group({"file": "r.json", "measured": True, "building_clear_m": 0.0, "collider_tri_m": 14.5,
                           "rim_step_m": 1.0, "auto": True, "_doc": "x"}) == []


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

def _scene(tmp: Path, *, roof_dz=0.0, shift=0.0, wall_on_road=False, extra_roof=False, measured=True, rows=None, other_group=False,
           row_over=None, accept=None, stand=True):
    """a project with one measured row and its gate OBJ: ground, a road beside the building, and (stand) walls and a flat roof"""
    row = _row(**(row_over or {}))
    (tmp / "data").mkdir(parents=True, exist_ok=True)
    (tmp / "data" / "centerline.local.json").write_text(json.dumps({"origin": ORIGIN}))
    (tmp / "rows.json").write_text(json.dumps([row] if rows is None else rows))
    groups = [dict({"file": "rows.json"}, **({"measured": True} if measured else {"auto": True}))]
    if accept is not None:
        groups[0]["accept_holds"] = accept
    if other_group:
        groups.append({"file": "rows.json", "auto": True})
    (tmp / "track.config.json").write_text(json.dumps({"scenery": {"bespoke": {"blocks": groups}}}))
    ring = [mm.to_xy(ORIGIN)(p) for p in row["footprint_lonlat"]]
    top = mm.roof_z(row, ORIGIN["elev_m"]) + roof_dz
    x0, x1 = min(p[0] for p in ring), max(p[0] for p in ring)
    z0 = min(p[1] for p in ring)
    out, n = [], [0]

    def obj(name, pts, faces):
        out.append(f"o {name}")
        out.extend(f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in pts)
        out.extend("f " + " ".join(str(n[0] + i + 1) for i in f) for f in faces)
        n[0] += len(pts)
    obj("1GRASS_0", [(x0 - 50, 28.0, z0 - 50), (x1 + 50, 28.0, z0 - 50), (x1 + 50, 28.0, z0 + 80), (x0 - 50, 28.0, z0 + 80)], [(0, 1, 2, 3)])
    road_z1 = z0 + 1.0 if wall_on_road else z0 - 4.0           # a road along the south side: under the wall, or 4 m clear
    obj("1ROAD_road", [(x0 - 50, 28.02, z0 - 20), (x1 + 50, 28.02, z0 - 20), (x1 + 50, 28.02, road_z1), (x0 - 50, 28.02, road_z1)], [(0, 1, 2, 3)])
    m = len(ring)
    built = [(x + shift, z) for x, z in ring]
    if stand:
        obj("BUILDING_TILTUP_SETIN_0", [(x, 27.85, z) for x, z in built] + [(x, top, z) for x, z in built],
            [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)])
        obj("ROOFTOP_TAN_0", [(x, top, z) for x, z in built], [(0, 1, 2), (0, 2, 3)])
    if extra_roof:
        obj("ROOFTOP_WHITE_0", [(x0 + 200, 40.0, z0), (x0 + 210, 40.0, z0), (x0 + 210, 40.0, z0 + 10)], [(0, 1, 2)])
    (tmp / "data" / "track.obj").write_text("\n".join(out) + "\n")
    return tmp


def _run(**kw):
    with tempfile.TemporaryDirectory() as d:
        return gate.run(_scene(Path(d), **kw))


def test_the_gate_passes_a_building_stood_as_measured():
    rep = _run()
    assert rep["verdict"] == "PASS" and rep["measured_rows"] == 1 and rep["failed_rows"] == 0
    r = rep["rows"][0]
    assert r["iou"] > 0.99 and abs(r["roof_err_m"]) < 1e-6 and r["on_road"] == 0 and r["on_kerb"] == 0 and r["why"] is None
    assert rep["extra_roofs"] == 0 and rep["extra_roofs_gated"] is True


def test_the_gate_fails_a_roof_at_the_wrong_height():
    assert _run(roof_dz=gate.ROOF_TOL_M - 0.05)["verdict"] == "PASS"
    for dz in (gate.ROOF_TOL_M + 0.05, -0.8, 3.0):
        rep = _run(roof_dz=dz)
        assert rep["verdict"] == "FAIL" and "off its measured elevation" in rep["rows"][0]["why"], dz
        assert abs(rep["rows"][0]["roof_err_m"] - dz) < 1e-6


def test_the_gate_fails_a_building_stood_somewhere_else():
    rep = _run(shift=1.5)
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["iou"] < gate.IOU_MIN and "IoU" in rep["rows"][0]["why"]
    rep = _run(shift=400.0)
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
        proj = _scene(Path(d), measured=False)
        rep = gate.run(proj)
        assert rep["verdict"] == "NOT ASKED" and rep["rows"] == []
        assert gate.main([str(proj)]) == 0
        (proj / "track.config.json").write_text(json.dumps({"name": "no scenery at all"}))
        assert gate.run(proj)["verdict"] == "NOT ASKED"


def test_the_gate_fails_on_a_refused_row_and_writes_its_report():
    with tempfile.TemporaryDirectory() as d:
        proj = _scene(Path(d), rows=[_row(), _row(key="a2", wall_h_m="12")])
        out = proj / "data" / "building_gate.json"
        assert gate.main([str(proj), "--json", str(out)]) == 1
        rep = json.loads(out.read_text())
        assert rep["verdict"] == "FAIL" and len(rep["refused_rows"]) == 1 and "a2" in rep["refused_rows"][0]
        assert rep["rows"][0]["key"] == "a1" and rep["rows"][0]["why"] is None


def test_a_held_row_left_unbuilt_passes_and_is_said():
    for over in ({"hold": "lidar high: possible canopy"}, {"roof_form": "pitched"}, {"roof_rim_m": 0.4}):
        rep = _run(row_over=over, stand=False)
        r = rep["rows"][0]
        assert rep["verdict"] == "PASS" and rep["held_not_built"] == 1 and rep["failed_rows"] == 0, over
        assert r["held_not_built"] is True and r["why"] is None and r["hold"] and r["hold_accepted_because"] is None
        assert rep["extra_roofs"] == 0 and rep["iou_min"] is None


def test_a_held_row_built_without_an_accepted_reason_fails():
    rep = _run(row_over={"hold": "lidar high: possible canopy"})
    r = rep["rows"][0]
    assert rep["verdict"] == "FAIL" and rep["held_not_built"] == 0 and rep["failed_rows"] == 1
    assert "HELD and built anyway" in r["why"] and "possible canopy" in r["why"]
    rep = _run(row_over={"roof_form": "multi-facet pitched"})
    assert rep["verdict"] == "FAIL" and "not flat" in rep["rows"][0]["why"]


def test_a_held_row_the_config_accepts_is_built_and_judged():
    rep = _run(row_over={"hold": "lidar low: a later storey"}, accept={"a1": "Kevin looked at the 2026 photograph: the storey is there"})
    r = rep["rows"][0]
    assert rep["verdict"] == "PASS" and rep["held_accepted"] == 1 and rep["held_not_built"] == 0
    assert r["iou"] > 0.99 and r["hold"] == "lidar low: a later storey" and "Kevin looked" in r["hold_accepted_because"]
    # accepted, it must then BE built, and right: an accepted row that is missing fails like any other
    rep = _run(row_over={"hold": "lidar low: a later storey"}, accept={"a1": "looked at"}, stand=False)
    assert rep["verdict"] == "FAIL" and rep["rows"][0]["why"] == "no built roof over its outline"


def test_the_gate_refuses_an_acceptance_that_accepts_nothing():
    rep = _run(accept={"a1": "it is fine"})
    assert rep["verdict"] == "FAIL" and any("which is not held" in w for w in rep["refused_rows"])
    rep = _run(accept={"a1": ""})
    assert rep["verdict"] == "FAIL" and any("gives no reason" in w for w in rep["refused_rows"])


def test_a_podiums_roof_under_a_held_tower_is_not_the_tower_built():
    """the held row is the tower; the podium's outer ring is roofed over under it at ANOTHER height: nothing fails"""
    with tempfile.TemporaryDirectory() as d:
        proj = _boxes(Path(d), [("podium", 0, 0, 40, 30, 1608.0, 9.0), ("tower", 12, 8, 28, 22, 1608.0, 120.0)], unbuilt=("tower",),
                      over={"tower": {"hold": "lidar high: a crown"}})
        rep = gate.run(proj)
    by = {r["key"]: r for r in rep["rows"]}
    assert rep["verdict"] == "PASS", rep["rows"]
    assert by["tower"]["held_not_built"] is True and by["podium"]["iou"] > 0.99 and rep["held_not_built"] == 1


def _boxes(tmp: Path, boxes, unbuilt=(), over=None):
    """a project of measured rows given as (key, e0, n0, e1, n1, ground, height) boxes, each built as it should be"""
    m_lon, m_lat = mm.meters_per_degree(ORIGIN["lat"])
    ll = lambda e, n: [ORIGIN["lon"] + e / m_lon, ORIGIN["lat"] + n / m_lat]
    rows, out, n = [], [], [0]

    def obj(name, pts, faces):
        out.append(f"o {name}")
        out.extend(f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in pts)
        out.extend("f " + " ".join(str(n[0] + i + 1) for i in f) for f in faces)
        n[0] += len(pts)
    obj("1GRASS_0", [(-100, 28.0, -100), (200, 28.0, -100), (200, 28.0, 200), (-100, 28.0, 200)], [(0, 1, 2, 3)])
    for key, e0, n0, e1, n1, g, h in boxes:
        rows.append(dict({"key": key, "footprint_lonlat": [ll(e0, n0), ll(e1, n0), ll(e1, n1), ll(e0, n1)], "wall_h_m": h,
                          "ground_navd88_m": g, "roof": "dark", "source": "a test box", "roof_form": "flat",
                          "roof_form_source": "a test audit"}, **((over or {}).get(key) or {})))
        if key in unbuilt:
            continue
        top = g - ORIGIN["elev_m"] + h
        c = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
        obj(f"BUILDING_TILTUP_SETIN_{key}", [(x, 27.85, z) for x, z in c] + [(x, top, z) for x, z in c],
            [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
        obj(f"ROOFTOP_DARK_{key}", [(x, top, z) for x, z in c], [(0, 1, 2), (0, 2, 3)])
    (tmp / "data").mkdir(parents=True, exist_ok=True)
    (tmp / "data" / "centerline.local.json").write_text(json.dumps({"origin": ORIGIN}))
    (tmp / "rows.json").write_text(json.dumps(rows))
    (tmp / "track.config.json").write_text(json.dumps({"scenery": {"bespoke": {"blocks": [{"file": "rows.json", "measured": True}]}}}))
    (tmp / "data" / "track.obj").write_text("\n".join(out) + "\n")
    return tmp


def test_a_tower_inside_its_podiums_outline_is_not_the_podiums_roof():
    """DRCOG's tiers: the cache keeps a podium's OUTER ring, so its roof runs under the tower standing inside it"""
    with tempfile.TemporaryDirectory() as d:
        rep = gate.run(_boxes(Path(d), [("podium", 0, 0, 40, 30, 1608.0, 9.0), ("tower", 12, 8, 28, 22, 1608.0, 120.0)]))
    assert rep["verdict"] == "PASS", rep["rows"]
    by = {r["key"]: r for r in rep["rows"]}
    assert by["podium"]["iou"] > 0.99 and abs(by["podium"]["roof_err_m"]) < 1e-6
    assert by["tower"]["iou"] > 0.99 and abs(by["tower"]["roof_err_m"]) < 1e-6
    assert rep["extra_roofs"] == 0 and rep["roof_islands_built"] == 2


def test_two_neighbours_of_one_height_sharing_a_wall_are_each_read():
    """their roofs weld into one island at the shared wall; each row still reads its own half"""
    with tempfile.TemporaryDirectory() as d:
        rep = gate.run(_boxes(Path(d), [("west", 0, 0, 20, 30, 1608.0, 15.0), ("east", 20, 0, 45, 30, 1608.0, 15.0)]))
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
    guarded = ("measured = massing.is_measured(group)", "why_g = massing.check_group(group)", "massing.check_row(b) for b in items",
               "massing.stale_acceptances(", "massing.accepted(group)", "massing.hold_of(row)", "massing.author_rows(b, ORIGIN)",
               "massing.ROW", "massing.neutral_refusals(used, ovr0)")
    assert len(uses) == 10 and all(any(g in ln for g in guarded) for ln in uses), uses
    # and every one of them sits under a measured guard: the first is the guard itself, the rest are indented under it
    first = body.index("measured = massing.is_measured(group)")
    assert "massing." not in body[:first].replace("import", "")
    # a measured row is not declared as a set-in deck to the seat gate (tools/house_seat_check.py reads tiers that share
    # outline points as one deck): every other set-in row still is
    assert 'if r.get("set_in") and not r.get("measured")]' in src


def test_denvers_pilot_rows_are_measured_rows_and_reproduce():
    cfg = json.loads((DENVER / "track.config.json").read_text(encoding="utf-8"))
    groups = cfg["scenery"]["bespoke"]["blocks"]
    assert len(groups) == 1 and groups[0]["measured"] is True and mm.check_group(groups[0]) == []
    rows = json.loads((DENVER / groups[0]["file"]).read_text(encoding="utf-8"))
    assert [r["key"] for r in rows] == ["drcog188", "drcog189", "drcog190", "drcog103"]
    assert [r["building"] for r in rows] == [173, 173, 173, 96]
    assert [r["wall_h_m"] for r in rows] == [4.57, 11.58, 16.76, 22.56]
    checked = []
    for r in rows:
        why, row = mm.check_row(r)
        assert why is None and "DRCOG Building Roofprints 2024" in r["source"] and "roof audit (PLAYBOX Codex" in r["source"]
        assert "roof audit (PLAYBOX Codex, bridge request 45" in r["roof_form_source"] and "edge rim:" in r["roof_form_source"]
        checked.append(row)
    # building 173's three roofs were MEASURED flat with no rim and are not held; building 96's roof form is unresolved
    # (two planes at about 26 deg): it is held, the config accepts no reason, so it is not built
    assert [r["roof_form"] for r in checked] == ["flat", "flat", "flat", "mixed/unresolved"]
    assert [mm.hold_of(r) is None for r in checked] == [True, True, True, False]
    assert "roof form unresolved" in mm.hold_of(checked[3]) and not any("roof_rim_m" in r for r in checked)
    assert mm.accepted(groups[0]) == {} and mm.stale_acceptances(checked, groups[0]) == []
    audit = json.loads((DENVER / "source/buildings/roof_audit.pilot.json").read_text(encoding="utf-8"))
    assert "PLAYBOX Codex" in audit["_whose"] and audit["_from"]["sha256"].startswith("9d830940e8378afd")
    assert {k: v["roof_form"] for k, v in audit["rows"].items()} == {
        "drcog188": "flat/low-slope", "drcog189": "flat/low-slope", "drcog190": "flat/low-slope", "drcog103": "mixed/unresolved"}
    assert all(v["verdict"] == "agree" for v in audit["rows"].values())
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "rows.json"
        subprocess.run([sys.executable, str(DENVER / "source/buildings/measured_rows.py"), str(DENVER), str(out), "173", "96"],
                       check=True, capture_output=True)
        assert json.loads(out.read_text()) == rows
        bad = subprocess.run([sys.executable, str(DENVER / "source/buildings/measured_rows.py"), str(DENVER), str(out), "334163"],
                             capture_output=True, text=True)
        # the Capitol is held in the plan and has no geometry in the cache: it cannot be a row at all
        assert bad.returncode != 0 and "no geometry in the cache" in (bad.stderr + bad.stdout)


def test_denvers_chain_binds_the_neutral_wall_and_runs_the_gates():
    cfg = json.loads((DENVER / "track.config.json").read_text(encoding="utf-8"))
    ovr = {k.upper(): v for k, v in cfg["texture_overrides"].items()}
    assert mm.neutral_refusals({"BUILDING_" + mm.ROW}, ovr) == []
    ship = json.loads((DENVER / "ship.json").read_text(encoding="utf-8"))
    assert "bespoke" in ship["steps"]["author"]
    assert "house_seat" in ship["steps"]["gate"] and "buildings_source" in ship["steps"]["gate"]
    assert "source/bespoke/buildings.pilot.json" in ship["sync_in"]["required"]
    assert "gate_buildings_source()" in (ROOT / "tools" / "ship_track.sh").read_text(encoding="utf-8")
    assert math.isclose(cfg["scenery"]["bespoke"]["blocks"][0]["collider_tri_m"], 14.5)
