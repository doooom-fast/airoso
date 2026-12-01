"""tools/barrier_bands.py race.corridor.arc_nose_zones (opt-in, 2026-12-01): the declaration's own checks.

A zone needs integer from / to and a why; absent means no zone (every whole-street corner keeps its whole arc).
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
