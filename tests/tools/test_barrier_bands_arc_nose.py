"""tools/barrier_bands.py race.corridor.arc_nose_zones (opt-in, 2026-12-01): the declaration's own checks, and the
strict endpoint reading it shares with hard_min_zones and radius_zones.

A zone needs integer from / to and a why; absent means no zone (every whole-street corner keeps its whole arc).
Endpoints are JSON integers only: a fraction, a boolean, a numeric string or a negative number is refused, never coerced
(PLAYBOX Codex's review, 2026-12-02: {from: 5.9, to: true} had parsed as v5-v1, a zone wrapping almost the whole lap).
Plain ``test_*`` for tests/run_tests.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import barrier_bands as BB  # noqa: E402


def test_absent_is_no_zone():
    assert BB._arc_nose_zones(None) == ([], [])
    assert BB._arc_nose_zones([]) == ([], [])


def test_zone_parsed():
    out, fails = BB._arc_nose_zones([{"from": 5, "to": 20, "why": "a real island's nose in the corner"}])
    assert fails == [] and out == [{"from": 5, "to": 20}]


def test_zone_needs_why():
    out, fails = BB._arc_nose_zones([{"from": 5, "to": 20}])
    assert out == [] and len(fails) == 1 and "says no why" in fails[0]


def test_zone_needs_integers():
    out, fails = BB._arc_nose_zones([{"from": "a", "to": 20, "why": "x"}])
    assert out == [] and len(fails) == 1 and "integer from / to" in fails[0]


def _refused(entry):
    out, fails = BB._arc_nose_zones([entry])
    return out == [] and len(fails) == 1 and "integer from / to" in fails[0]


def test_zone_refuses_fraction_and_boolean():
    assert _refused({"from": 5.9, "to": True, "why": "probe"})
    assert _refused({"from": 5.0, "to": 20, "why": "x"})
    assert _refused({"from": 5, "to": False, "why": "x"})


def test_zone_refuses_numeric_string_negative_and_missing():
    assert _refused({"from": "5", "to": 20, "why": "x"})
    assert _refused({"from": -1, "to": 20, "why": "x"})
    assert _refused({"from": 5, "why": "x"})
    assert _refused("5-20")


def test_bad_entry_does_not_hide_a_good_one():
    out, fails = BB._arc_nose_zones([{"from": 5.9, "to": True, "why": "probe"}, {"from": 5, "to": 20, "why": "real"}])
    assert out == [{"from": 5, "to": 20}] and len(fails) == 1


# hard_min_zones and radius_zones (2026-11-27) read their endpoints and minimum through the same strict check.
def test_hard_min_zone_parsed_and_strict():
    P = {"clear_hard_min_m": 6.5}
    ok = {"from": 60, "to": 79, "clear_hard_min_m": 5.3, "why": "a real median"}
    assert BB._hard_min_zones([ok], P) == ([{"from": 60, "to": 79, "min": 5.3}], [])
    for bad in ({**ok, "from": 5.9}, {**ok, "to": True}, {**ok, "from": "60"}, {**ok, "from": -1},
                {**ok, "clear_hard_min_m": True}, {**ok, "clear_hard_min_m": "3.6"}, "60-79"):
        out, fails = BB._hard_min_zones([bad], P)
        assert out == [] and len(fails) == 1 and "integer from / to" in fails[0], bad


def test_radius_zone_parsed_and_strict():
    ok = {"from": 13, "to": 18, "radius_min_m": BB.RADIUS_MIN_M / 2, "why": "a real nose"}
    assert BB._radius_zones([ok]) == ([{"from": 13, "to": 18, "min": BB.RADIUS_MIN_M / 2}], [])
    for bad in ({**ok, "from": 5.9}, {**ok, "to": False}, {**ok, "to": "18"}, {**ok, "to": -3},
                {**ok, "radius_min_m": True}, {**ok, "radius_min_m": None}, 7):
        out, fails = BB._radius_zones([bad])
        assert out == [] and len(fails) == 1 and "integer from / to" in fails[0], bad
