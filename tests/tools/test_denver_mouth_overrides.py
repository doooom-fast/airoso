"""tracks/denver-grand-prix/source/draft/mouth_stubs.py: one mouth's own width and line (draft_line.mouths.overrides).

A side street's stub is built at its OSM class's width [invented] on OSM's way. Where the street's kerbs are measured and
the class width is wrong for it, the config names that mouth with its width and a sideways shift. Every other stub keeps
the class table's width and OSM's line exactly. Plain ``test_*`` for tests/run_tests.py."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "tracks" / "denver-grand-prix"
_spec = importlib.util.spec_from_file_location("dgp_mouth_stubs", T / "source" / "draft" / "mouth_stubs.py")
ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ms)
CLASSES = {"tertiary": 10.0, "secondary": 10.0}


def test_an_unnamed_stub_is_the_class_table_s_and_unmoved():
    w, shift, ov = ms.stub_measure("mouth_tertiary_3", "tertiary", CLASSES, {"mouth_tertiary_15": {"name": "mouth_tertiary_15", "width_m": 5.0}})
    assert (w, shift, ov) == (10.0, 0.0, None)
    xy = [(0.0, 0.0), (3.0, 0.0), (6.0, 1.0)]
    assert ms.shifted(xy, 0.0) == xy


def test_a_named_stub_takes_its_own_width_and_shift():
    ovs = {"m": {"name": "m", "width_m": 5.0, "shift_left_m": -1.0}, "n": {"name": "n", "shift_left_m": 2.0}}
    assert ms.stub_measure("m", "tertiary", CLASSES, ovs)[:2] == (5.0, -1.0)
    assert ms.stub_measure("n", "secondary", CLASSES, ovs)[:2] == (10.0, 2.0)          # width left to the class


def test_shift_is_to_the_left_of_the_stub_s_own_direction():
    east = [(0.0, 0.0), (3.0, 0.0), (6.0, 0.0)]
    assert ms.shifted(east, 1.5) == [(0.0, 1.5), (3.0, 1.5), (6.0, 1.5)]               # heading east, left is north
    north = [(0.0, 0.0), (0.0, 3.0)]
    got = ms.shifted(north, 2.0)
    assert all(abs(x + 2.0) < 1e-12 for x, _y in got) and [y for _x, y in got] == [0.0, 3.0]   # heading north, left is west


def test_an_extension_runs_straight_on_or_turns_gently_onto_a_bearing():
    east = [(0.0, 0.0), (3.0, 0.0)]
    assert ms.extended(east, 0.0) == east
    got = ms.extended(east, 7.0)                                   # 3 + 3 + 1 m, straight on
    assert [round(x, 9) for x, _y in got[2:]] == [6.0, 9.0, 10.0] and all(abs(y) < 1e-12 for _x, y in got)
    south = ms.extended(east, 30.0, 180.0)                         # heading east, onto due south, 10 degrees a point
    import math
    hs = [math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360.0 for a, b in zip(south, south[1:])]
    assert all(abs((h1 - h0 + 180.0) % 360.0 - 180.0) <= ms.EXTEND_TURN_DEG + 1e-9 for h0, h1 in zip(hs, hs[1:]))
    assert abs(hs[-1] - 180.0) < 1e-9                              # nine points of 10 degrees, then due south
    assert abs(sum(math.dist(a, b) for a, b in zip(south[1:], south[2:])) - 30.0) < 1e-9


def test_the_config_s_overrides_are_named_measured_and_reasoned():
    mc = json.loads((T / "track.config.json").read_text(encoding="utf-8"))["draft_line"]["mouths"]
    rep = json.loads((T / "data" / "mouth_stubs.report.json").read_text(encoding="utf-8"))
    built = {s["name"]: s for s in rep["stubs"]}
    excluded = {e["name"] for e in mc.get("exclude") or []}
    for ov in mc.get("overrides") or []:
        assert ov["name"] not in excluded, ov["name"]
        assert len(ov.get("why", "")) > 80, "an override says what was measured"
        assert 3.0 <= float(ov.get("width_m", 10.0)) <= 20.0 and abs(float(ov.get("shift_left_m", 0.0))) <= 6.0
        assert 0.0 <= float(ov.get("extend_m", 0.0)) <= 30.0
        assert built[ov["name"]]["override"]["width_m"] == float(ov.get("width_m", mc["widths"][built[ov["name"]]["class"]]))
