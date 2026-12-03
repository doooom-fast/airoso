"""Denver GP: measured-massing rows (tools/measured_massing.py) for chosen buildings, straight from the DRCOG tables and a
roof audit.

    python tracks/denver-grand-prix/source/buildings/measured_rows.py tracks/denver-grand-prix <out.json> <Building_ID> [...]
        [--audit source/buildings/roof_audit.pilot.json]

A row per roof-level polygon of each building named, with nothing the sources did not measure:

  footprint_lonlat   drcog.cache.json's ring (the roofprint's OUTER ring, at the eave; a polygon whose source has a hole is
                     held here until the hole comes back, where the audit says it has one)
  wall_h_m           drcog.table.json drcog_height_m: DRCOG's stereo height, feet x 0.3048, over the building's common lowest
                     ground ("for pitched roofs the highest point")
  ground_navd88_m    drcog.table.json ground_ft x 0.3048: DRCOG's Ground_Elevation for that building (whole feet). It reads as
                     NAVD88: over the 1,082 polygons the 2020 lidar agrees with, it is 0.44 m (median) under the lidar's
                     ground ring, as a lowest point under a median should be (README.md)
  roof               the colour class tools/plan_buildings.py read off the 2023-09-25 NAIP inside the footprint
                     (source/bespoke/buildings.json "roof"): white / tan / dark
  roof_form          what the ROOF AUDIT measured: "flat" where it reads flat/low-slope (a dominant plane under 5 deg), else
                     the audit's own word (pitched, multi-facet pitched, mixed/unresolved, unresolved). Never assumed
  roof_form_source   the audit, its plane numbers and its rim result for this polygon
  roof_rim_m         only where the audit resolved a raised rim (its edge_rim "supported raised rim")
  hold               every reason not to stand it yet, each with whose it is: the audit's own hold or review note, an audit
                     height verdict other than "agree", a polygon the audit did not cover, the 11-25 table's hold or its
                     no-roof-in-2020 flag. No hold = the key is left out
  source             where the footprint and height came from, and both lidar checks on the height
  _note              optional: what a person saw on a source about this row (measured_notes.json, keyed by row)

The audit table is another agent's measurement (its file says whose). The planner's class, form and skin are NOT carried:
they are its [invented] defaults. A held row is written, with its hold, and tools/author_bespoke_blend.py does not stand
it unless the config accepts the hold by name with a reason. A polygon with no geometry or no roof colour cannot be a row at
all and is refused here.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FT = 0.3048
AUDIT_FLAT = "flat/low-slope"            # the audit's word for a roof it measured flat
AUDIT_RIM = "supported raised rim"       # ... and for a rim it resolved


def main(argv):
    track, out = Path(argv[1]), Path(argv[2])
    rest = argv[3:]
    audit_rel = "source/buildings/roof_audit.pilot.json"
    if "--audit" in rest:
        i = rest.index("--audit")
        audit_rel = rest[i + 1]
        del rest[i:i + 2]
    ids = [int(a) for a in rest]
    table = json.loads((track / "source/buildings/drcog.table.json").read_text())
    geom = {r["key"]: r["geom"] for r in json.loads((track / "source/buildings/drcog.cache.json").read_text())}
    roof = {r["key"]: r["roof"] for r in json.loads((track / "source/bespoke/buildings.json").read_text())}
    notes_p = track / "source/buildings/measured_notes.json"
    notes = json.loads(notes_p.read_text()) if notes_p.exists() else {}
    audit_doc = json.loads((track / audit_rel).read_text())
    audit, whose = audit_doc["rows"], f"roof audit (PLAYBOX Codex, bridge request 45; {audit_rel})"
    rows, bad = [], []
    for bid in ids:
        mine = [t for t in table if t["building_id"] == bid]
        if not mine:
            bad.append(f"building {bid}: not in drcog.table.json")
        for t in sorted(mine, key=lambda t: t["object_id"]):
            k = t["key"]
            if k not in geom or k not in roof:
                bad.append(f"{k} (building {bid}): " + ("no geometry in the cache" if k not in geom else "no roof colour class"))
                continue
            li = t.get("lidar_2020") or {}
            a = audit.get(k)
            holds = []
            if t["held"]:
                holds.append(f"11-25 plan: {t['held']}")
            if t["post_2020"]:
                holds.append("11-25 plan: no roof stood there in the May 2020 lidar")
            if a is None:
                holds.append(f"{whose}: this polygon is not in it, so its roof form and rim are not measured")
                form, form_src = "unresolved", f"not in the {whose}"
            else:
                if a["verdict"] != "agree":
                    holds.append(f"{whose}: height verdict {a['verdict']!r} (lidar p95 {a['height_p95_m']} m against DRCOG {a['stereo_height_m']} m)")
                for c in ("source_hold", "hold_or_review"):
                    if a.get(c):
                        holds.append(f"{whose}: {a[c]}")
                form = "flat" if a["roof_form"] == AUDIT_FLAT else (a["roof_form"] or "unresolved")
                plane = (f"dominant plane {a['dominant_slope_deg']} deg holding {round(100 * a['plane_inlier_share'])} % of the samples"
                         if a.get("dominant_slope_deg") is not None else "no plane fitted")
                if a.get("second_plane_slope_deg") is not None:
                    plane += f", a second at {a['second_plane_slope_deg']} deg holding {round(100 * (a.get('second_plane_share') or 0))} %"
                form_src = (f"{whose}, 2020 lidar: {a['roof_form'] or 'no form'}; {plane}; edge rim: {a['edge_rim']} "
                            f"({a['edge_sectors_raised']} of {a['edge_sectors_usable']} usable sectors raised); roof returns "
                            f"p10 / p50 / p95 {a['height_p10_m']} / {a['height_p50_m']} / {a['height_p95_m']} m over its ground ring")
            row = {
                "key": k, "building": bid, "footprint_lonlat": geom[k],
                "wall_h_m": t["drcog_height_m"], "ground_navd88_m": round(t["ground_ft"] * FT, 2), "roof": roof[k],
                "roof_form": form, "roof_form_source": form_src,
                "source": (f"DRCOG Building Roofprints 2024 (CC BY 3.0): roofprint {t['object_id']} of building {bid} ({t['type']}), "
                           f"{round(t['drcog_height_m'] / FT)} ft stereo height over the building's ground at {t['ground_ft']} ft; "
                           f"2020 USGS lidar, 11-25 pass: {t['lidar_verdict']} (roof p95 {li.get('p95_m')} m over {li.get('n_roof')} "
                           f"returns, ground {li.get('ground_m')} m)"
                           + (f"; {whose}: {a['verdict']} (p95 {a['height_p95_m']} m over ground {a['ground_z_m']} m)" if a else "")
                           + "; roof colour class off the 2023-09-25 NAIP")}
            if a is not None and a["edge_rim"] == AUDIT_RIM and a.get("edge_rim_est_m"):
                row["roof_rim_m"] = a["edge_rim_est_m"]
            if holds:
                row["hold"] = "; ".join(holds)
            if isinstance(notes.get(k), str) and notes[k].strip():
                row["_note"] = notes[k]
            rows.append(row)
    if bad:
        raise SystemExit("measured_rows: refused, nothing written:\n  " + "\n  ".join(bad))
    out.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"measured_rows: {len(rows)} row(s) of {len(ids)} building(s) -> {out}")
    for r in rows:
        print(f"  {r['key']}: building {r['building']}, {len(r['footprint_lonlat'])} points, wall {r['wall_h_m']} m over ground "
              f"{r['ground_navd88_m']} m, roof {r['roof']}, form {r['roof_form']}" + (f"  HELD: {r['hold']}" if r.get("hold") else ""))


if __name__ == "__main__":
    main(sys.argv)
