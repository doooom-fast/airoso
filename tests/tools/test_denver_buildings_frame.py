"""Denver GP buildings: the frame the plan's footprints are in.

The plan's rings are DRCOG's native ones (tracks/denver-grand-prix/source/buildings/native_roofprints.py), which need no
datum shift. The 11-25 pass's rings came from the map service as WGS 84 and stand 1.12 m off the road; they are kept as
fetched, and the audits' vector (drcog.registration.json) is kept as the independent cross-check. These tests run on the
committed files alone: no delivery, no network, no pyproj."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
TRACK = ROOT / "tracks" / "denver-grand-prix"
B = TRACK / "source" / "buildings"

from scripts.geometry.projection import _meters_per_degree  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, B / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


cross = _load("check_registration")
native = _load("native_roofprints")


def _json(name):
    return json.loads((B / name).read_text(encoding="utf-8"))


REG = _json("drcog.registration.json")
M_LON, M_LAT = _meters_per_degree(REG["origin_lon_lat"][1])


def _en(p):
    return (p[0] - REG["origin_lon_lat"][0]) * M_LON, (p[1] - REG["origin_lon_lat"][1]) * M_LAT


def test_the_vector_is_the_audits_and_names_its_evidence():
    assert (REG["east_m"], REG["north_m"]) == (0.866, -0.713)
    assert REG["served_as"] == "drcog-map-service-wgs84"
    assert cross.check_registration(REG) == []
    assert len(REG["evidence"]) >= 3 and all(e.get("who") and e.get("finding") for e in REG["evidence"])
    assert REG["origin_lon_lat"] == [-104.9849, 39.7401]


def test_a_registration_that_moves_nothing_or_has_no_evidence_is_refused():
    assert any("moves nothing" in w for w in cross.check_registration(dict(REG, east_m=0, north_m=0)))
    assert any("evidence" in w for w in cross.check_registration(dict(REG, evidence=REG["evidence"][:1])))
    assert any("number of metres" in w for w in cross.check_registration(dict(REG, east_m="0.866")))
    assert any("only" in w for w in cross.check_registration(dict(REG, served_as="track-frame")))


def test_the_vector_moves_a_ring_east_and_south_by_what_it_says():
    ring = [[-104.9839307, 39.7401943], [-104.9839314, 39.7402594], [-104.99, 39.745]]
    moved = cross.to_track_frame(ring, REG)
    for p, q in zip(ring, moved):
        (e0, n0), (e1, n1) = _en(p), _en(q)
        assert abs((e1 - e0) - 0.866) < 0.006 and abs((n1 - n0) + 0.713) < 0.006     # 7 decimals: half a centimetre
        assert e1 > e0 and n1 < n0
    assert cross.as_served(moved, REG) == ring


def test_the_as_served_file_is_the_one_the_vector_names_and_is_kept_as_fetched():
    got = hashlib.sha256((TRACK / REG["applies_to"]["file"]).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert got == REG["applies_to"]["sha256"]
    served = _json("drcog.cache.served.json")
    assert len(served) == REG["applies_to"]["rows"] == 2206
    assert not any("frame" in r for r in served), "the as-served file carries no frame: it is the fetch, not a placement"


def test_every_cache_row_says_what_frame_its_ring_is_in():
    cache = _json("drcog.cache.json")
    assert len(cache) == 2206
    for r in cache:
        assert r["frame"] == {"served_as": "track-frame", "how": native.HOW}, r["key"]


def test_the_cache_is_the_native_set_not_the_vector():
    """THE CROSS-CHECK: every as-served vertex, moved by the audits' vector, is the native vertex of the same index within
    a few centimetres. Outer rings and holes; nothing hand-edited could pass this for 46,467 vertices."""
    res = cross.compare(_json("drcog.cache.served.json"), _json("drcog.cache.json"), REG)
    assert res["refusals"] == []
    assert res["rows"] == 2206 and res["vertices"] == 46467
    s = cross.summary(res)
    assert s["over_tolerance"] == 0 and s["distance_m"]["max"] <= 0.015 < cross.CROSS_TOL_M
    assert abs(s["east_m"]["median"]) <= 0.01 and abs(s["north_m"]["median"]) <= 0.012
    assert s == _json("drcog.native.provenance.json")["cross_check_vector_against_native"]


def test_the_cross_check_sees_a_ring_left_as_served_or_moved_by_hand():
    served, cache = _json("drcog.cache.served.json")[:40], [dict(r) for r in _json("drcog.cache.json")[:40]]
    assert cross.summary(cross.compare(served, cache, REG))["over_tolerance"] == 0
    left = [dict(r) for r in cache]
    left[3] = dict(left[3], geom=served[3]["geom"])                      # one ring never corrected: 1.12 m off
    s = cross.summary(cross.compare(served, left, REG))
    assert s["over_tolerance"] == len(served[3]["geom"]) and 1.10 < s["distance_m"]["max"] < 1.14
    nudged = [dict(r) for r in cache]
    nudged[5] = dict(nudged[5], geom=[[p[0] + 0.000002, p[1]] for p in nudged[5]["geom"]])   # 17 cm east, by hand
    assert cross.summary(cross.compare(served, nudged, REG))["over_tolerance"] == len(nudged[5]["geom"])
    short = [dict(r) for r in cache]
    short[7] = dict(short[7], geom=short[7]["geom"][:-1])
    assert any("points" in w for w in cross.compare(served, short, REG)["refusals"])
    assert any("not in the cache" in w for w in cross.compare(served, cache[:-1], REG)["refusals"])


def test_the_planned_footprints_are_the_caches_rings():
    cache = {r["key"]: r for r in _json("drcog.cache.json")}
    plan = json.loads((TRACK / "source" / "bespoke" / "buildings.json").read_text(encoding="utf-8"))
    assert len(plan) == 2203
    for r in plan:
        assert r["footprint_lonlat"] == cache[r["key"]]["geom"], r["key"]


def test_the_planned_footprints_moved_east_and_south_from_the_as_served_ones():
    served = {r["key"]: r for r in _json("drcog.cache.served.json")}
    plan = json.loads((TRACK / "source" / "bespoke" / "buildings.json").read_text(encoding="utf-8"))
    de, dn = [], []
    for r in plan:
        for p, q in zip(served[r["key"]]["geom"], r["footprint_lonlat"]):
            (e0, n0), (e1, n1) = _en(p), _en(q)
            de.append(e1 - e0)
            dn.append(n1 - n0)
    assert 0.85 < min(de) and max(de) < 0.88 and -0.73 < min(dn) and max(dn) < -0.70


def test_the_native_delivery_is_named_by_six_digests_and_a_wrong_file_is_refused():
    prov = _json("drcog.native.provenance.json")
    assert len(prov["files"]) == 6 and sum(1 for f in prov["files"] if f.get("manifest")) == 1
    assert all(len(f["sha256"]) == 64 for f in prov["files"])
    assert sum(f["features"] for f in prov["files"] if not f.get("manifest")) == 2218
    assert "CC BY 3.0" in prov["source"] and "PLAYBOX Codex" in prov["fetched_by"]
    assert prov["taken_here"]["rows"] == 2206 and prov["taken_here"]["holes"] == 197
    held = {int(h["key"][len("drcog"):]) for h in _json("drcog.held.json")}
    assert set(prov["taken_here"]["not_rows"]) == held, "the native polygons with no row are exactly the held ones"
    with tempfile.TemporaryDirectory() as d:
        for f in prov["files"]:
            (Path(d) / f["file"]).write_text("[]", encoding="utf-8")
        try:
            native.read_delivery(d, prov)
        except SystemExit as e:
            assert "is not the delivered file" in str(e)
        else:
            raise AssertionError("a file that is not the delivered one was read")


def test_a_native_ring_becomes_the_as_served_rings_order():
    origin = REG["origin_lon_lat"]
    ring_en = [[0.0, 0.0], [0.0, 10.0], [20.0, 10.0], [20.0, 0.0], [0.0, 0.0]]          # closed, clockwise (DRCOG's)
    got = native.ring_lonlat(ring_en, origin, M_LON, M_LAT)
    assert len(got) == 4, "open: the closing point is not repeated"
    en = [tuple(round(v, 2) for v in _en(p)) for p in got]
    assert en == [(0.0, 0.0), (20.0, 0.0), (20.0, 10.0), (0.0, 10.0)], "the same start, the other way round"
    assert all(round(p[0], 7) == p[0] and round(p[1], 7) == p[1] for p in got)


def test_the_holes_came_with_the_native_set_and_lie_inside_their_rings():
    cache = _json("drcog.cache.json")
    holed = [r for r in cache if r.get("holes")]
    assert len(holed) == 152 and sum(len(r["holes"]) for r in holed) == 197

    def inside(ring, p):
        x, y, hit = p[0], p[1], False
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                hit = not hit
        return hit

    for r in holed:
        for h in r["holes"]:
            cx, cy = sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
            assert any(inside(r["geom"], q) for q in h + [[cx, cy]]), r["key"]


def test_the_road_check_was_run_on_the_native_footprints():
    rc = _json("road_check.json")
    assert rc["polygons"] == 2203 and rc["polygons_with_holes"] == 152 and rc["holes"] == 197
    for lb in ("main", "pr71"):
        v = rc["versions"][lb]
        assert [x["key"] for x in v["on_the_lap_ribbon"]] == ["drcog13631", "drcog8", "drcog11192", "drcog16564"]
        assert v["road_reaches_into_a_hole_of"] == [] and v["within_60_m_of_the_lap"] == 516
    assert rc["versions"]["main"]["within_3_m_of_the_lap"] == 38 and rc["versions"]["pr71"]["within_3_m_of_the_lap"] == 39
    assert math.isclose(rc["versions"]["main"]["on_the_lap_ribbon"][0]["lap_m"], -0.28)
