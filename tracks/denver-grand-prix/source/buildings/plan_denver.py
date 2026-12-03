"""Run tools/plan_buildings.py on Denver's DRCOG roofprints with its same-building dedupe off.

    python tracks/denver-grand-prix/source/buildings/plan_denver.py tracks/denver-grand-prix source/buildings/plan.json

Why: the planner drops a footprint whose centroid lies inside an earlier one (the same building drawn by two sources). DRCOG
draws ONE source, a polygon per roof level, and its tiers never overlap: a podium carries a hole where its tower stands, so the
tower's centroid lies inside the podium's OUTER ring (the cache schema keeps outer rings only) and would be dropped. Here every
tier stands. The podium's roof under its tower is hidden inside the tower's walls; a hole that no other tier fills (a
courtyard) is roofed over, and drcog_buildings.py's table counts those. Nothing else in the planner changes.
"""
import sys
from pathlib import Path

AIROSO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(AIROSO / "tools"))
import plan_buildings  # noqa: E402

plan_buildings.dedupe = lambda recs, overlap=None: recs
sys.argv = [str(AIROSO / "tools" / "plan_buildings.py")] + sys.argv[1:]
sys.exit(plan_buildings.main())
