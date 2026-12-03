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


def TO_LL(q):
    return (ORIGIN["lon"] + q[0] / M_LON, ORIGIN["lat"] + q[1] / M_LAT)


def _rect(cx, cy, long_m, short_m, deg):
    """a rectangle's lon / lat ring, its long axis turned deg from east"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    pts = [(-long_m / 2, -short_m / 2), (long_m / 2, -short_m / 2), (long_m / 2, short_m / 2), (-long_m / 2, short_m / 2)]
    return [list(TO_LL((cx + a * c - b * s, cy + a * s + b * c))) for a, b in pts]


def _gable(**over):
    r = {"key": "g1", "footprint_lonlat": _rect(100.0, 50.0, 40.0, 20.0, 30.0), "wall_h_m": 5.0, "ground_navd88_m": 1600.0,
         "roof": "white", "source": "a roofprint", "roof_form": "gable", "roof_form_source": "the lidar fit",
         "roof_fit": {"ridge_axis": "long", "ridge_m": 7.0, "eave_m": 5.0, "pitch": 0.2, "rms_m": 0.1, "kept": 0.98, "n_roof": 900}}
    r.update(over)
    return r


def _shed(**over):
    ring = _rect(100.0, 50.0, 30.0, 10.0, 0.0)
    r = {"key": "s1", "footprint_lonlat": ring, "wall_h_m": 4.0, "ground_navd88_m": 1600.0, "roof": "dark", "source": "a roofprint",
         "roof_form": "shed", "roof_form_source": "the lidar fit",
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
    assert j["roof_z_want"] == [25.0, 27.0] and j["roof_z_built"] == [25.0, 27.0] and j["roof_spread_m"] == 2.0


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

