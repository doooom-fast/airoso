"""Denver GP: write a measured block's rows from its pinned authority tables.

    python tracks/denver-grand-prix/source/buildings/measured_rows.py tracks/denver-grand-prix [<rows file of the group>]

The block is a `"measured": true` group of track.config.json scenery.bespoke.blocks. Its "authority" names the buildings
it declares and the four tables its rows come from, each pinned by sha256:

  table   source/buildings/drcog.table.json: DRCOG's roofprints, one row per roof level (key, object id, Building_ID, the
          stereo height, the building's ground in feet, the 11-25 plan's own hold and lidar check)
  plan    source/bespoke/buildings.json: the planned footprint of each key and the roof colour class read off the aerial
  cache   source/buildings/drcog.cache.json: DRCOG's NATIVE rings in the track frame (native_roofprints.py): the outer ring
          the plan's footprint must be, the holes, and the frame every row is in
  audit   source/buildings/roof_audit.pilot.json: PLAYBOX Codex's roof audit of the same polygons, as reissued inside the
          native rings (height verdict, the MEASURED roof form and edge rim, its holds). Another agent's measurement; the
          file says whose

Nothing is derived here: tools/measured_massing.py expected_rows does it (joined on key AND Building_ID; every roofprint of
every declared building, built or held), and the author and the gate derive the same rows from the same pinned tables and
refuse a rows file that differs. This script only writes that set to the group's file, adding measured_notes.json's
reading to a row as its `_note` (a note is not compared and builds nothing). A table that is not its pinned file, a join
that does not hold or a roofprint with no footprint stops it, and nothing is written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
import measured_massing as massing  # noqa: E402


def main(argv):
    track = Path(argv[1])
    cfg = json.loads((track / "track.config.json").read_text(encoding="utf-8"))
    groups = [g for g in ((cfg.get("scenery") or {}).get("bespoke") or {}).get("blocks") or [] if massing.is_measured(g)]
    if len(argv) > 2:
        groups = [g for g in groups if g.get("file") == argv[2]]
    if len(groups) != 1:
        raise SystemExit(f"measured_rows: {len(groups)} measured group(s) match; name the group's rows file")
    g = groups[0]
    bad = massing.check_group(g)
    rows, why = ([], []) if bad else massing.expected_rows(track, g["authority"])
    bad += why
    if bad:
        raise SystemExit("measured_rows: refused, nothing written:\n  " + "\n  ".join(bad))
    notes_p = track / "source/buildings/measured_notes.json"
    notes = json.loads(notes_p.read_text(encoding="utf-8")) if notes_p.exists() else {}
    for r in rows:
        if isinstance(notes.get(r["key"]), str) and notes[r["key"]].strip():
            r["_note"] = notes[r["key"]]
    (track / g["file"]).write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print(f"measured_rows: {len(rows)} row(s) of buildings {g['authority']['buildings']} -> {g['file']}")
    for r in rows:
        print(f"  {r['key']}: building {r['building']}, {len(r['footprint_lonlat'])} points, wall {r['wall_h_m']} m over ground "
              f"{r['ground_navd88_m']} m, roof {r['roof']}, form {r['roof_form']}" + (f"  HELD: {r['hold']}" if r.get("hold") else ""))


if __name__ == "__main__":
    main(sys.argv)
