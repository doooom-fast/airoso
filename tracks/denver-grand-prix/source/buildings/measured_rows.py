"""Denver GP: measured-massing rows (tools/measured_massing.py) for chosen buildings, straight from the DRCOG tables.

    python tracks/denver-grand-prix/source/buildings/measured_rows.py tracks/denver-grand-prix <out.json> <Building_ID> [...]

A row per roof-level polygon of each building named, with nothing the source did not measure:

  footprint_lonlat   drcog.cache.json's ring (the roofprint's outer ring, at the eave)
  wall_h_m           drcog.table.json drcog_height_m: DRCOG's stereo height, feet x 0.3048, over the building's common lowest ground
  ground_navd88_m    drcog.table.json ground_ft x 0.3048: DRCOG's Ground_Elevation for that building (whole feet). It reads as
                     NAVD88: over the 1,082 polygons the 2020 lidar agrees with, it is 0.44 m (median) under the lidar's
                     ground ring, as a lowest point under a median should be (README.md)
  roof               the colour class tools/plan_buildings.py read off the 2023-09-25 NAIP inside the footprint
                     (source/bespoke/buildings.json "roof"): white / tan / dark
  source             where each of those came from, and the 2020 lidar's verdict on the height
  _note              optional: what a person saw on a source about this row (measured_notes.json, keyed by row)

The planner's class, form and skin are NOT carried: they are its [invented] defaults. A held polygon, one the lidar does
not agree with, or one built after 2020 is refused here rather than stood quietly: name it in --allow <key> once it has
been looked at.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FT = 0.3048


def main(argv):
    track, out = Path(argv[1]), Path(argv[2])
    rest = argv[3:]
    allow = {rest[i + 1] for i, a in enumerate(rest) if a == "--allow"}
    ids = [int(a) for i, a in enumerate(rest) if a != "--allow" and (i == 0 or rest[i - 1] != "--allow")]
    table = json.loads((track / "source/buildings/drcog.table.json").read_text())
    geom = {r["key"]: r["geom"] for r in json.loads((track / "source/buildings/drcog.cache.json").read_text())}
    roof = {r["key"]: r["roof"] for r in json.loads((track / "source/bespoke/buildings.json").read_text())}
    notes_p = track / "source/buildings/measured_notes.json"
    notes = json.loads(notes_p.read_text()) if notes_p.exists() else {}
    rows, bad = [], []
    for bid in ids:
        mine = [t for t in table if t["building_id"] == bid]
        if not mine:
            bad.append(f"building {bid}: not in drcog.table.json")
        for t in sorted(mine, key=lambda t: t["object_id"]):
            k = t["key"]
            why = ("held: " + str(t["held"]) if t["held"] else
                   f"the 2020 lidar reads {t['lidar_verdict']}" if t["lidar_verdict"] != "agree" else
                   "no roof stood there in 2020" if t["post_2020"] else
                   "no geometry in the cache" if k not in geom else
                   "no roof colour class in source/bespoke/buildings.json" if k not in roof else None)
            if why and k not in allow:
                bad.append(f"{k} (building {bid}): {why}")
                continue
            li = t.get("lidar_2020") or {}
            rows.append({
                "key": k, "building": bid, "footprint_lonlat": geom[k],
                "wall_h_m": t["drcog_height_m"], "ground_navd88_m": round(t["ground_ft"] * FT, 2), "roof": roof[k],
                "source": (f"DRCOG Building Roofprints 2024 (CC BY 3.0): roofprint {t['object_id']} of building {bid} ({t['type']}), "
                           f"{round(t['drcog_height_m'] / FT)} ft stereo height over the building's ground at {t['ground_ft']} ft; "
                           f"2020 USGS lidar {t['lidar_verdict']} (roof p95 {li.get('p95_m')} m over {li.get('n_roof')} returns, "
                           f"ground {li.get('ground_m')} m); roof colour class off the 2023-09-25 NAIP")})
            if isinstance(notes.get(k), str) and notes[k].strip():
                rows[-1]["_note"] = notes[k]
    if bad:
        raise SystemExit("measured_rows: refused, nothing written:\n  " + "\n  ".join(bad))
    out.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"measured_rows: {len(rows)} row(s) of {len(ids)} building(s) -> {out}")
    for r in rows:
        print(f"  {r['key']}: building {r['building']}, {len(r['footprint_lonlat'])} points, wall {r['wall_h_m']} m over ground "
              f"{r['ground_navd88_m']} m, roof {r['roof']}")


if __name__ == "__main__":
    main(sys.argv)
