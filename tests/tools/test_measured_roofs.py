"""Measured pitched roofs (2026-12-03, opt-in by a row; tools/measured_roofs.py): the fitted planes a measured-massing row
may carry, checked strictly, cut into planar parts of the source ring and handed to the author as its own "shed" rows.
Plain ``test_*`` functions for tests/run_tests.py.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import measured_massing as mm  # noqa: E402
import measured_roofs as mr  # noqa: E402

ORIGIN = {"lon": -104.9849, "lat": 39.7401, "elev_m": 1580.0}
TO_XY = mm.to_xy(ORIGIN)
M_LON, M_LAT = mm.meters_per_degree(ORIGIN["lat"])
TRACK = {"served_as": "track-frame", "how": "fetched in the track's own frame (a test)"}   # every measured row says its frame


def TO_LL(q):
    return (ORIGIN["lon"] + q[0] / M_LON, ORIGIN["lat"] + q[1] / M_LAT)


def _rect(cx, cy, long_m, short_m, deg):
    """a rectangle's lon / lat ring, its long axis turned deg from east"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    pts = [(-long_m / 2, -short_m / 2), (long_m / 2, -short_m / 2), (long_m / 2, short_m / 2), (-long_m / 2, short_m / 2)]
    return [list(TO_LL((cx + a * c - b * s, cy + a * s + b * c))) for a, b in pts]


def _gable(**over):
    r = {"key": "g1", "footprint_lonlat": _rect(100.0, 50.0, 40.0, 20.0, 30.0), "wall_h_m": 5.0, "ground_navd88_m": 1600.0,
         "roof": "white", "source": "a roofprint", "roof_form": "gable", "roof_form_source": "the lidar fit", "frame": dict(TRACK),
         "roof_fit": {"ridge_axis": "long", "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2, "rms_m": 0.1, "kept": 0.98, "n_roof": 900}}
    r.update(over)
    return r


def _shed(**over):
    ring = _rect(100.0, 50.0, 30.0, 10.0, 0.0)
    r = {"key": "s1", "footprint_lonlat": ring, "wall_h_m": 4.0, "ground_navd88_m": 1600.0, "roof": "dark", "source": "a roofprint",
         "roof_form": "shed", "roof_form_source": "the lidar fit", "frame": dict(TRACK),
         "roof_fit": {"ref_lonlat": list(TO_LL((100.0, 50.0))), "h_m": 5.0, "gx": 0.0, "gy": 0.2, "low_m": 4.0, "high_m": 6.0,
                      "rms_m": 0.1, "kept": 0.99, "n_roof": 300}}
    r.update(over)
    return r


def _fit(row, **over):
    return dict(row, roof_fit=dict(row["roof_fit"], **over))


def test_oriented_box_is_the_fits_own():
    """the pure box equals tools/lidar_roof_forms.py obox (numpy), which the fit's a / b coordinates are along"""
    import lidar_roof_forms as lrf
    for ring in ([TO_XY(p) for p in _rect(10.0, -5.0, 40.0, 20.0, 30.0)], [TO_XY(p) for p in _rect(0.0, 0.0, 12.0, 30.0, 75.0)],
                 [(0, 0), (30, 0), (30, 12), (22, 12), (22, 10), (0, 10)]):
        c, u, v, hw, hh, fill = mr.oriented_box(ring)
        C, U, V, HW, HH, FILL = lrf.obox(ring)
        assert max(abs(c[0] - C[0]), abs(c[1] - C[1]), abs(u[0] - U[0]), abs(u[1] - U[1]), abs(v[0] - V[0]), abs(v[1] - V[1]),
                   abs(hw - HW), abs(hh - HH), abs(fill - FILL)) < 1e-9


def test_good_rows_pass_and_flat_rows_are_none_of_its_business():
    assert mr.check(_gable(), TO_XY) is None
    assert mr.check(_shed(), TO_XY) is None
    flat = dict(_gable(), roof_form="flat")
    flat.pop("roof_fit")
    assert mr.check(flat, TO_XY) is None and not mr.is_pitched(flat)
    assert mr.is_pitched(_gable()) and mr.is_pitched(_shed())


def test_a_pitched_roof_is_stood_as_fitted_or_not_at_all():
    no_fit = _gable()
    no_fit.pop("roof_fit")
    assert mr.check(no_fit, TO_XY) is None and not mr.is_pitched(no_fit)                    # named, not fitted: held, not stood
    assert mm.hold_of(mm.check_row(no_fit)[1]) is not None
    assert "its roof_form is 'flat'" in mr.check(dict(_gable(), roof_form="flat"), TO_XY)
    assert "its roof_form is 'hip'" in mr.check(dict(_gable(), roof_form="hip"), TO_XY)      # a hip is not stood here
    hip = dict(_gable(), roof_form="hip")
    hip.pop("roof_fit")
    assert mr.check(hip, TO_XY) is None and not mr.is_pitched(hip)                          # ... it stays held, by the massing rule
    assert "not the fit's record" in mr.check(dict(_gable(), roof_fit="see the table"), TO_XY)


def test_the_massing_rows_carry_it():
    """through tools/measured_massing.py: a pitched row is checked, not held, and stands as the author's shed rows; a flat
    row is exactly what it was"""
    why, row = mm.check_row(_gable())
    assert why is None and mm.hold_of(row) is None
    why, rows = mm.author_rows(_gable(), ORIGIN)
    assert why is None and [r["key"] for r in rows] == ["g1.r0", "g1.r1"] and all(r["form"] == "shed" for r in rows)
    assert all("roof_fit" not in r and "roof_form" not in r for r in rows)                   # not the author's keys
    assert abs(rows[0]["roof_z_m"] - (1600.0 - 1580.0 + 5.0)) < 1e-6
    why, row = mm.check_row(dict(_gable(), wall_h_m=7.0))                                    # the flat stand-in's wall: refused
    assert row is None and "walls stand to its eaves" in why
    flat = {k: v for k, v in _gable().items() if k != "roof_fit"}
    flat["roof_form"] = "flat"
    assert mm.author_rows(flat, ORIGIN) == (None, [mm.author_row(flat, ORIGIN["elev_m"])[1]])
    held = dict(_gable(), hold="the audit holds its height")                                 # its own hold still holds it
    assert "the audit holds its height" in mm.hold_of(mm.check_row(held)[1])
    rim = dict(_gable(), roof_rim_m=0.6)
    assert "raised rim" in mm.hold_of(mm.check_row(rim)[1])


def test_nothing_is_coerced():
    for bad in (True, "0.2", None, float("nan")):
        assert mr.check(_fit(_gable(), pitch=bad), TO_XY) is not None, bad
        assert mr.check(_fit(_shed(), gx=bad), TO_XY) is not None, bad
        assert mr.check(_fit(_shed(), rms_m=bad), TO_XY) is not None, bad
    assert "n_roof" in mr.check(_fit(_gable(), n_roof=900.0), TO_XY)
    assert "n_roof" in mr.check(_fit(_gable(), n_roof=True), TO_XY)
    assert "ridge_axis" in mr.check(_fit(_gable(), ridge_axis="across"), TO_XY)
    assert "ref_lonlat" in mr.check(_fit(_shed(), ref_lonlat=[100.0, 50.0, 1.0]), TO_XY)
    assert "exactly" in mr.check(_fit(_gable(), parapet_m=0.7), TO_XY)                      # a look is not a fitted number
    missing = _gable()
    missing["roof_fit"] = {k: v for k, v in missing["roof_fit"].items() if k != "eave_m"}
    assert "missing eave_m" in mr.check(missing, TO_XY)


def test_the_rows_numbers_must_be_one_fits():
    assert "not its eave_m" in mr.check(_fit(_gable(), eave_m=5.5), TO_XY)                  # ridge - pitch x half is 5.0
    assert "not the low_m / high_m" in mr.check(_fit(_shed(), high_m=7.0), TO_XY)
    assert "walls stand to its eaves" in mr.check(dict(_gable(), wall_h_m=7.0), TO_XY)       # the flat stand-in's wall
    assert "that is a flat roof" in mr.check(dict(_fit(_gable(), ridge_m=5.2, pitch=0.02), wall_h_m=5.0), TO_XY)
    assert "not a roof over walls" in mr.check(dict(_fit(_gable(), ridge_m=1.9, eave_m=-0.1), wall_h_m=-0.1), TO_XY)


def test_no_gable_on_a_ring_that_does_not_fill_its_box():
    ell = [list(TO_LL(p)) for p in ((0, 0), (40, 0), (40, 8), (20, 8), (20, 20), (0, 20))]      # fills 0.70
    r = dict(_gable(footprint_lonlat=ell))
    assert "fills 0.70 of its box" in mr.check(r, TO_XY)


def test_a_gable_is_two_planes_of_the_source_ring():
    row = _gable()
    why, parts = mr.planes(row, TO_XY, TO_LL)
    assert why is None and len(parts) == 2
    ring = [TO_XY(p) for p in row["footprint_lonlat"]]
    assert abs(sum(mr._area(p["ring"]) for p in parts) - mr._area(ring)) < 1e-6           # the two halves are the ring
    h = mr.height_fn(row, TO_XY)
    for p in parts:
        assert abs(p["low_m"] - 5.0) < 1e-6 and abs(p["high_m"] - 7.0) < 1e-6
        for x, y in p["ring"]:                                                             # each half is ONE plane, the fit's
            mine = p["h_m"] + p["gx"] * (x - p["ref_xy"][0]) + p["gy"] * (y - p["ref_xy"][1])
            assert abs(mine - h(x, y)) < 1e-9
    assert abs(h(*TO_XY(TO_LL((100.0, 50.0)))) - 7.0) < 1e-9                               # the ridge runs through the box's centre


def test_the_short_axis_ridge_turns_the_planes():
    row = _gable(roof_fit={"ridge_axis": "short", "ridge_m": 9.0, "eave_m": 5.0, "pitch": 0.2, "rms_m": 0.1, "kept": 0.98, "n_roof": 900})
    assert mr.check(row, TO_XY) is None                                                    # 9 - 0.2 x 20 = 5
    why, parts = mr.planes(row, TO_XY, TO_LL)
    assert why is None and len(parts) == 2 and all(abs(p["high_m"] - 9.0) < 1e-6 and abs(p["low_m"] - 5.0) < 1e-6 for p in parts)
    assert all(abs(mr._area(p["ring"]) - 400.0) < 1e-4 for p in parts)                     # each half 20 x 20


def test_a_notched_ring_keeps_its_notch():
    ring = [(0, 0), (40, 0), (40, 20), (30, 20), (30, 17), (0, 17)]                         # fills 0.8875 of its 40 x 20 box
    row = _gable(footprint_lonlat=[list(TO_LL(p)) for p in ring],
                 roof_fit={"ridge_axis": "long", "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2, "rms_m": 0.1, "kept": 0.98, "n_roof": 900})
    assert mr.check(row, TO_XY) is None
    why, parts = mr.planes(row, TO_XY, TO_LL)
    assert why is None and abs(sum(mr._area(p["ring"]) for p in parts) - mr._area(ring)) < 1e-4
    assert abs(mr._area(ring) - 710.0) < 1e-4                                              # not the box's 800: the roof is the ring's


def test_the_authors_rows_are_its_own_sheds():
    row = _gable()
    base = {"key": "g1", "footprint_lonlat": row["footprint_lonlat"], "wall_h_m": 5.0, "roof": "white", "source": "a roofprint",
            "form": "flat", "skin": "tiltup", "set_in": {"ground_navd88": 1600.0}, "roof_z_m": 1600.0 - 1580.0 + 5.0}
    why, rows = mr.author_rows(row, base, TO_XY, TO_LL)
    assert why is None and [r["key"] for r in rows] == ["g1.r0", "g1.r1"]
    h = mr.height_fn(row, TO_XY)
    for r in rows:
        assert r["form"] == "shed" and r["skin"] == "tiltup" and r["set_in"] == {"ground_navd88": 1600.0} and r["roof"] == "white"
        assert abs(r["wall_h_m"] - 5.0) < 1e-6 and abs(r["ridge_h_m"] - 7.0) < 1e-6 and abs(r["roof_z_m"] - 25.0) < 1e-6
        rx, ry = TO_XY(r["plane"]["ref_lonlat"])
        for p in r["footprint_lonlat"]:                                                    # the author's own shed formula
            x, y = TO_XY(p)
            assert abs(r["plane"]["h_m"] + r["plane"]["gx"] * (x - rx) + r["plane"]["gy"] * (y - ry) - h(x, y)) < 1e-6
    why, rows = mr.author_rows(_shed(), dict(base, key="s1", footprint_lonlat=_shed()["footprint_lonlat"], wall_h_m=4.0, roof_z_m=24.0),
                               TO_XY, TO_LL)
    assert why is None and len(rows) == 1 and rows[0]["key"] == "s1" and rows[0]["form"] == "shed"
    assert abs(rows[0]["wall_h_m"] - 4.0) < 1e-6 and abs(rows[0]["ridge_h_m"] - 6.0) < 1e-6 and abs(rows[0]["roof_z_m"] - 24.0) < 1e-6


def test_a_ring_beside_its_ridge_is_refused():
    """planes() refuses a gable whose ring has nothing on one side of the ridge line (the clip leaves no part there)"""
    assert mr._clip([(0, 0), (10, 0), (10, 1), (0, 1)], (0.0, 1.0), 5.0) == []
    assert abs(mr._area(mr._clip([(0, 0), (10, 0), (10, 4), (0, 4)], (0.0, 1.0), 1.0)) - 30.0) < 1e-9


def _built(row, lift=0.0, flat_at=None, on_box=False):
    """the roof triangles a build would stand for a pitched row: its planar parts, fanned (plan (x, z), heights, island)"""
    ground_z = row["ground_navd88_m"] - ORIGIN["elev_m"]
    if on_box:
        c, u, v, hw, hh, _ = mr.oriented_box([TO_XY(p) for p in row["footprint_lonlat"]])
        box = [(c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1]) for a, b in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        row = dict(row, footprint_lonlat=[list(TO_LL(p)) for p in box])
    _why, parts = mr.planes(row, TO_XY, TO_LL)
    tris = []
    for i, p in enumerate(parts):
        ring = p["ring"]
        z = [ground_z + lift + (flat_at if flat_at is not None else p["h_m"] + p["gx"] * (x - p["ref_xy"][0]) + p["gy"] * (y - p["ref_xy"][1]))
             for x, y in ring]
        for k in range(1, len(ring) - 1):
            tris.append(([ring[0], ring[k], ring[k + 1]], (z[0], z[k], z[k + 1]), i))
    return tris, ground_z


def _judge(row, **kw):
    tris, ground_z = _built(row, **kw)
    ring = [TO_XY(p) for p in row["footprint_lonlat"]]
    return mr.judge_built(mm.check_row(row)[1], ring, tris, ground_z, TO_XY, lambda r, polys: mm.iou(r, polys, 0.05), 0.98)


def test_the_gate_passes_a_roof_stood_as_fitted():
    for row in (_gable(), _shed()):
        j = _judge(row)
        assert j["why"] is None and j["iou"] >= 0.999 and j["plane_err_m"] <= 1e-6, j
    j = _judge(_gable())
    assert (j["roof_z_want"], j["ridge_z_want"], j["roof_z_built"], j["ridge_z_built"], j["roof_spread_m"]) == (25.0, 27.0, 25.0, 27.0, 2.0)


def test_a_flat_stand_in_for_a_pitched_roof_fails():
    for row, top in ((_gable(), 7.0), (_shed(), 6.0)):
        j = _judge(row, flat_at=top)                       # the whole outline level at the fit's highest height
        assert j["why"] and "flat stand-in" in j["why"] and "LEVEL roof stands over 100%" in j["why"], j
        j = _judge(row, flat_at=row["wall_h_m"])           # ... or at its eave
        assert j["why"] and "flat stand-in" in j["why"], j


def test_a_roof_off_its_planes_fails():
    j = _judge(_gable(), lift=0.5)                        # the right shape, half a metre high
    assert j["why"] and "lies on its fitted planes" in j["why"] and "misses by 0.50 m" in j["why"], j
    assert _judge(_gable(), lift=0.04)["why"] is None     # within the tolerance


def test_a_roof_on_the_box_is_not_the_rings_roof():
    ring = [(0, 0), (40, 0), (40, 20), (30, 20), (30, 17), (0, 17)]
    row = _gable(footprint_lonlat=[list(TO_LL(p)) for p in ring])
    assert _judge(row)["why"] is None
    j = _judge(row, on_box=True)                          # the author's pitched_roof would have roofed the 40 x 20 box
    assert j["why"] and "IoU" in j["why"] and j["iou"] < 0.98, j


def test_nothing_built_is_said():
    row = _gable()
    ring = [TO_XY(p) for p in row["footprint_lonlat"]]
    j = mr.judge_built(mm.check_row(row)[1], ring, [], 20.0, TO_XY, lambda r, polys: mm.iou(r, polys, 0.05), 0.98)
    assert j["why"] == "no built roof over its outline"



# --- the roof-form tables as a pinned authority, and the gate on a built pitched building (2026-12-03) -------------------
import json  # noqa: E402
import tempfile  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))   # tests/run_tests.py loads a file by path: its folder is not on the path
import building_gate as gate  # noqa: E402
import test_measured_massing as tm  # noqa: E402  (its synthetic authority tables and frame)

GABLED = [tm._poly("g1", 21, 5, 80, 20, 100, 42, 7.0, form="multi-facet pitched")]      # 20 m (E) x 22 m (N): the ridge runs north
G_FIT = {"status": "measured", "n_roof": 900, "form": "gable_long", "ground_m": 1608.4,
         "fits": {"gable_long": {"rms_m": 0.11, "kept": 0.98, "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2, "valid": True},
                  "flat": {"rms_m": 0.6, "kept": 0.9, "h_m": 6.0}}}
G_RULE = {"key": "g1", "building_id": 5, "verdict": "pitched: build", "why": None, "fit_why": None,
          "audit": {"roof_form": "multi-facet pitched", "dominant_slope_deg": 11.3, "second_plane_slope_deg": 11.3, "height_verdict": "agree"},
          "aerial_look": {"look": "ok", "note": "a gabled roof, the ridge running north"}}


def _roof_tables(tmp, auth, fits, rules):
    """the two roof-form tables of a test block written and pinned into its authority"""
    (tmp / "source/roof_fits.json").write_text(json.dumps({"buildings": fits}, indent=1) + "\n", encoding="utf-8")
    pin = mm.sha256_file(tmp / "source/roof_fits.json")
    (tmp / "source/roof_rule.json").write_text(json.dumps({"forms_table_sha256": pin, "polygons": rules}, indent=1) + "\n", encoding="utf-8")
    return dict(auth, roof_fits={"file": "source/roof_fits.json", "sha256": pin, "label": "the test fit"},
                roof_rule={"file": "source/roof_rule.json", "sha256": mm.sha256_file(tmp / "source/roof_rule.json")})


def _derive(polys=GABLED, fits=None, rules=None):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        auth = _roof_tables(tmp, tm._write_tables(tmp, polys), {"g1": G_FIT} if fits is None else fits, [G_RULE] if rules is None else rules)
        return mm.expected_rows(tmp, auth)


def test_a_fit_that_passed_the_rule_reaches_the_row():
    rows, why = _derive()
    assert why == [] and len(rows) == 1
    r = rows[0]
    assert r["roof_form"] == "gable" and r["wall_h_m"] == 5.0 and r["ground_navd88_m"] == 1608.4       # the eave, over the lidar ground
    assert r["roof_fit"] == {"ridge_axis": "long", "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2, "rms_m": 0.11, "kept": 0.98, "n_roof": 900}
    assert "the test fit, 2020 lidar: gable_long, 11.3 deg" in r["roof_form_source"] and "Before the fit: the test audit" in r["roof_form_source"]
    assert mm.hold_of(mm.check_row(r)[1]) is None                                                    # measured pitched: not held
    assert mm.compare_rows(rows, rows) == []
    for name, bad in (("dropped", {k: v for k, v in r.items() if k != "roof_fit"}), ("retyped", dict(r, roof_fit=dict(r["roof_fit"], pitch=0.25))),
                      ("a key added", dict(r, roof_fit=dict(r["roof_fit"], parapet_m=0.7)))):
        assert any("its fitted roof (roof_fit) is not the roof-form tables'" in w for w in mm.compare_rows([bad], rows)), name


def test_the_fits_own_reason_joins_the_hold_and_the_audits_is_not_said_twice():
    held = dict(G_RULE, verdict="held", why="the lidar fit is 'poor' (residual 0.6 m); audit hold: mixed", fit_why="the lidar fit is 'poor' (residual 0.6 m)")
    rows, why = _derive(rules=[held])
    assert why == [] and rows[0]["hold"] == "the test fit: the lidar fit is 'poor' (residual 0.6 m)" and "roof_fit" not in rows[0]
    rows, why = _derive(rules=[dict(held, fit_why=None)])                                            # held by the audit alone
    assert why == [] and "hold" not in rows[0] and mm.hold_of(mm.check_row(rows[0])[1]) is not None   # ... and still held (not flat)
    rows, why = _derive(rules=[])                                                                    # not in the rule table at all
    assert why == [] and "its roof form has no second measurement" in rows[0]["hold"]


def test_flat_by_both_says_so_and_changes_nothing_else():
    flat = [tm._poly("g1", 21, 5, 80, 20, 100, 42, 7.0)]
    fit = {"status": "measured", "n_roof": 400, "form": "shed", "ground_m": 1608.4, "fits": {"shed": {"rms_m": 0.26, "kept": 0.9, "low_m": 6.6, "high_m": 7.4}}}
    rule = dict(G_RULE, verdict="flat: confirmed by both", low_slope_fall_m=0.85)
    with tempfile.TemporaryDirectory() as d:
        base = mm.expected_rows(Path(d), tm._write_tables(Path(d), flat))[0][0]
    rows, why = _derive(flat, {"g1": fit}, [rule])
    assert why == [] and {k: v for k, v in rows[0].items() if k != "roof_form_source"} == {k: v for k, v in base.items() if k != "roof_form_source"}
    assert rows[0]["roof_form_source"] == base["roof_form_source"] + ("; the test fit, 2020 lidar: shed, residual 0.26 m over 400 roof points "
                                                                     "(one low-slope plane falling 0.85 m across the roof: recorded, stood flat)")


def test_the_roof_tables_join_or_the_block_is_refused():
    _rows, why = _derive(rules=[dict(G_RULE, building_id=6)])
    assert any("the roof-form tables have it in building 6" in w for w in why)
    _rows, why = _derive(rules=[dict(G_RULE, verdict="flat: confirmed by both")])                    # the audit calls it pitched
    assert any("the two do not join" in w for w in why)
    _rows, why = _derive(fits={})                                                                    # a verdict with no fit behind it
    assert any("holds no form for it" in w for w in why)
    _rows, why = _derive(fits={"g1": dict(G_FIT, form="hip", fits={"hip": {"rms_m": 0.1, "kept": 1.0, "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2}})})
    assert any("not a form measured massing stands" in w for w in why)
    unaudited = [tm._poly("g1", 21, 5, 80, 20, 100, 42, 7.0, in_audit=False)]                        # no audit line: held for that, untouched
    rows, why = _derive(unaudited)
    assert why == [] and "roof_fit" not in rows[0] and "this polygon is not in it" in rows[0]["hold"] and "the test fit" not in rows[0]["hold"]


def test_the_roof_tables_are_one_pinned_authority():
    a = tm._auth()
    assert any("named together or not at all" in w for w in mm.check_authority(dict(a, roof_fits={"file": "f.json", "sha256": "e" * 64, "label": "x"})))
    both = dict(a, roof_fits={"file": "f.json", "sha256": "e" * 64, "label": "the fit"}, roof_rule={"file": "r.json", "sha256": "f" * 64})
    assert mm.check_authority(both) == [] and mm.check_authority(a) == []
    assert any("roof_fits.label" in w for w in mm.check_authority(dict(both, roof_fits={"file": "f.json", "sha256": "e" * 64})))
    assert any("roof_rule.sha256" in w for w in mm.check_authority(dict(both, roof_rule={"file": "r.json", "sha256": "abc"})))
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        auth = _roof_tables(tmp, tm._write_tables(tmp, GABLED), {"g1": G_FIT}, [G_RULE])
        (tmp / "source/roof_fits.json").write_text(json.dumps({"buildings": {"g1": dict(G_FIT, ground_m=1600.0)}}), encoding="utf-8")
        _rows, why = mm.expected_rows(tmp, auth)                                                     # a fit changed without its pin
        assert any("authority.roof_fits" in w and "not the pinned file" in w for w in why)
        auth2 = _roof_tables(tmp, tm._write_tables(tmp, GABLED), {"g1": G_FIT}, [G_RULE])
        (tmp / "source/roof_rule.json").write_text(json.dumps({"forms_table_sha256": "0" * 64, "polygons": [G_RULE]}), encoding="utf-8")
        auth2["roof_rule"]["sha256"] = mm.sha256_file(tmp / "source/roof_rule.json")
        _rows, why = mm.expected_rows(tmp, auth2)                                                    # a rule made from other fits
        assert any("was not made from authority.roof_fits" in w for w in why)


def _pitched_project(tmp, *, flat_at=None, level_walls=False, no_collider=False):
    """a project whose one building is a measured gable, and the gate OBJ of it built: each planar part's roof on its plane,
    its walls rising to it, its collider level at the eave (as the author's "shed" rows stand)"""
    auth = _roof_tables(tmp, tm._write_tables(tmp, GABLED), {"g1": G_FIT}, [G_RULE])
    (tmp / "track.config.json").write_text(json.dumps({"scenery": {"bespoke": {"blocks": [{"file": "rows.json", "measured": True, "authority": auth}]}}}), encoding="utf-8")
    expected, why = mm.expected_rows(tmp, auth)
    assert why == [], why
    (tmp / "rows.json").write_text(json.dumps(expected), encoding="utf-8")
    (tmp / "data").mkdir(parents=True, exist_ok=True)
    (tmp / "data" / "centerline.local.json").write_text(json.dumps(
        {"origin": tm.ORIGIN, "points_xyz_m": [[float(x), 28.0, 0.0] for x in range(-60, 260, 3)]}), encoding="utf-8")
    row = mm.check_row(expected[0])[1]
    to_xy = mm.to_xy(tm.ORIGIN)
    to_ll = lambda q: (tm.ORIGIN["lon"] + q[0] / tm.M_LON, tm.ORIGIN["lat"] + q[1] / tm.M_LAT)
    _why, parts = mr.planes(row, to_xy, to_ll)
    ground_z = row["ground_navd88_m"] - tm.ORIGIN["elev_m"]
    out, n = [], [0]

    def obj(name, pts, faces):
        out.append(f"o {name}")
        out.extend(f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in pts)
        out.extend("f " + " ".join(str(n[0] + i + 1) for i in f) for f in faces)
        n[0] += len(pts)
    nx, nz = 28, 14                                          # the built ground, 5 m cells
    gp = [(5.0 * i, 28.0, 5.0 * j) for j in range(nz + 1) for i in range(nx + 1)]
    obj("1GRASS_0", gp, [t for j in range(nz) for i in range(nx) for t in ((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1),
                                                                          (j * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))])
    obj("1ROAD_road", [(-100, 28.02, 0), (300, 28.02, 0), (300, 28.02, 16), (-100, 28.02, 16)], [(0, 1, 2), (0, 2, 3)])
    for i, p in enumerate(parts):
        ring, m = p["ring"], len(p["ring"])
        at = lambda x, z: ground_z + (flat_at if flat_at is not None else p["h_m"] + p["gx"] * (x - p["ref_xy"][0]) + p["gy"] * (z - p["ref_xy"][1]))
        tops = [at(x, z) for x, z in ring]
        wall_tops = [ground_z + p["low_m"]] * m if level_walls else tops
        obj(f"BUILDING_TILTUP_SETIN_g1_{i}", [(x, 27.85, z) for x, z in ring] + [(x, t, z) for (x, z), t in zip(ring, wall_tops)],
            [t for k in range(m) for t in ((k, (k + 1) % m, m + (k + 1) % m), (k, m + (k + 1) % m, m + k))])
        obj(f"ROOFTOP_TAN_g1_{i}", [(x, t, z) for (x, z), t in zip(ring, tops)], [(0, k, k + 1) for k in range(1, m - 1)])
        if not no_collider:
            cx, cz = sum(x for x, _ in ring) / m, sum(z for _, z in ring) / m
            inset = [(x + (cx - x) / math.hypot(cx - x, cz - z) * 0.03, z + (cz - z) / math.hypot(cx - x, cz - z) * 0.03) for x, z in ring]
            eave = ground_z + p["low_m"]
            obj(f"1WALL_TILTUP_g1_{i}", [(x, 27.85, z) for x, z in inset] + [(x, eave, z) for x, z in inset],
                [t for k in range(m) for t in ((k, (k + 1) % m, m + (k + 1) % m), (k, m + (k + 1) % m, m + k))])
    (tmp / "data" / "track.obj").write_text("\n".join(out) + "\n", encoding="utf-8")
    return tmp


def _gate(**kw):
    with tempfile.TemporaryDirectory() as d:
        return gate.run(_pitched_project(Path(d), **kw))


def test_the_gate_passes_a_gabled_building_stood_as_fitted():
    rep = _gate()
    r = rep["rows"][0]
    assert rep["verdict"] == "PASS" and rep["refused_rows"] == [], (rep["refused_rows"], r.get("why"))
    assert r["roof_form"] == "gable" and r["iou"] >= 0.98 and r["plane_err_m"] <= 0.01 and r["why"] is None
    assert (r["roof_z_want"], r["ridge_z_want"], r["roof_z_built"], r["ridge_z_built"]) == (33.4, 35.4, 33.4, 35.4)   # 28.4 + 5 and + 7
    assert r["walls_cover"] >= 0.98 and r["collider_cover"] >= 0.98 and rep["extra_roofs"] == 0
    json.dumps(rep)                                          # the report is plain data (no function left in a row)


def test_the_gate_fails_a_flat_stand_in_for_the_gable():
    for top in (7.0, 5.0):                                   # level at the ridge, or at the eave
        rep = _gate(flat_at=top)
        assert rep["verdict"] == "FAIL" and "flat stand-in for a roof measured gable" in rep["rows"][0]["why"], rep["rows"][0]["why"]


def test_the_gate_fails_walls_that_stop_at_the_eave_under_the_gable():
    rep = _gate(level_walls=True)                           # the gable ends left open under the roof
    assert rep["verdict"] == "FAIL" and "its walls stand round" in rep["rows"][0]["why"], rep["rows"][0]["why"]
    rep = _gate(no_collider=True)                           # ... and a missing collider 20 m from the lap fails as for any row
    assert rep["verdict"] == "FAIL" and "its collider stands round" in rep["rows"][0]["why"], rep["rows"][0]["why"]


def test_a_group_without_the_two_tables_never_reaches_any_of_this():
    """absent roof_fits / roof_rule (and so absent roof_fit) the rows, the author's row and the comparison are the flat path's
    own: the roof-form code is not called at all, and a derived row has no key a row had not before"""
    saved = (mr.from_tables, mr.author_rows, mr.planes, mr.judge_built)

    def never(*_a, **_k):
        raise AssertionError("the roof-form path was entered for a group that names no roof tables")
    mr.from_tables = mr.author_rows = mr.planes = mr.judge_built = never
    try:
        with tempfile.TemporaryDirectory() as d:
            polys = [tm._poly("g1", 21, 5, 80, 20, 100, 42, 7.0), tm._poly("g2", 22, 5, 100, 20, 120, 42, 9.0, form="multi-facet pitched")]
            auth = tm._write_tables(Path(d), polys)
            assert not any(k in auth for k in mm.AUTHORITY_ROOFS)
            rows, why = mm.expected_rows(Path(d), auth)
        assert why == [] and [r["key"] for r in rows] == ["g1", "g2"]
        assert all("roof_fit" not in r and set(r) <= set(mm.ROW_KEYS) - {"roof_fit"} for r in rows)
        assert mm.hold_of(mm.check_row(rows[0])[1]) is None and mm.hold_of(mm.check_row(rows[1])[1]) is not None   # pitched by the audit: held, as before
        one_why, one = mm.author_row(rows[0], tm.ORIGIN["elev_m"])
        many_why, many = mm.author_rows(rows[0], tm.ORIGIN)
        assert one_why is None and many_why is None and many == [one] and json.dumps(many[0], sort_keys=True) == json.dumps(one, sort_keys=True)
        assert mm.compare_rows(rows, rows) == []
    finally:
        mr.from_tables, mr.author_rows, mr.planes, mr.judge_built = saved
