"""Pack the roof forms tools/lidar_roof_forms.py fitted into the derived table this folder keeps (roof_forms.fronting.json).

    python pack_roof_forms.py <roof_forms.all.json> <points.npz> <audit roof-levels.csv> <tile sha256> roof_forms.fronting.json

<roof_forms.all.json> and <points.npz> are the tool's `fit` and `extract` outputs for every row of
source/bespoke/buildings.json (lidar_roof_job.md says how they were made); neither enters the repo. The table keeps the
roof-level polygons PLAYBOX Codex's independent roof audit also measured (every roof of the lap-fronting buildings, and
everything within 60 m of the lap), so the two can be set side by side (roof_forms_compare.py), and for each: the tool's
status and lidar ground, every form's fitted numbers and residual, the chosen form, the levels. Part rings and slice
profiles are left out (a 'parts' fit keeps its parts' forms, heights, counts and residuals). numpy only.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv) -> int:
    allp, npz, audit, tile_sha, outp = Path(argv[0]), Path(argv[1]), Path(argv[2]), argv[3], Path(argv[4])
    doc = json.loads(allp.read_text(encoding="utf-8"))
    recs = json.loads(bytes(np.load(npz)["meta"]).decode("utf-8"))["recs"]
    keys = [r["roof_id"] for r in csv.DictReader(audit.open(encoding="utf-8"))]
    sys.path.insert(0, str(ROOT / "tools"))
    import lidar_building_heights as lh
    out, tally, missing = {}, {}, []
    for k in keys:
        b = doc["buildings"].get(k)
        if b is None:
            missing.append(k)
            continue
        rec = recs.get(k) or {}
        r = {"status": rec.get("status"), "n_roof": b.get("n_roof"), "form": b.get("form")}
        for f in ("ground_m", "ground_n", "ground_p10_p90", "cover", "roof_src"):
            if f in rec:
                r[f] = rec[f]
        for f in ("rms_m", "median_m", "box", "levels", "fits", "parapet_m", "edge", "parts_fit", "single", "_poor", "_how", "hillside"):
            if f in b:
                r[f] = b[f]
        if "parts" in b:
            r["parts"] = [{q: p[q] for q in ("form", "h_m", "n", "rms_m", "level", "low_m", "high_m", "eave_m", "ridge_m", "pitch",
                                           "parapet_m") if q in p} for p in b["parts"]]
        out[k] = r
        tally[str(r["form"])] = tally.get(str(r["form"]), 0) + 1
    res = {
        "_doc": "Roof forms of Denver's lap-fronting buildings, fitted to the 2020 lidar by tools/lidar_roof_forms.py (its "
                "header says how; every threshold in 'params' is that tool's and [invented] there). One record per roof-level "
                "polygon (the key of source/bespoke/buildings.json). Heights are metres over the tool's own lidar ground for "
                "that polygon ('ground_m', NAVD88: the median class-2 return in a ring outside its walls), NOT over DRCOG's "
                "common lowest ground. 'form': the tool's choice; null = not measured ('status' says why); 'poor' = no form "
                "holds it within the tool's GOOD_RMS_M; 'parts' = it took several. A form here is a measurement, not a "
                "licence to build: roof_forms_rule.md says which may be built, roof_forms.compare.json which pass.",
        "_whose": "Measured by Claude (the Mac session) on 2026-12-03 with the repo's tools, unchanged. Independent of PLAYBOX "
                  "Codex's roof audit (a different method on the same lidar), which chose the polygons.",
        "source": {"dataset": "USGS 3DEP CO_DRCOG_2_2020, public domain", "flown": "2020-05-27",
                   "nodes": "lidar_nodes.json (234 Entwine nodes, 66,238,425 bytes, each checked by SHA-256)",
                   "nodes_file_sha256": sha(HERE / "lidar_nodes.json"),
                   "tile": "the nodes as one EPSG:32613 tile (ept_nodes_to_tile.py), 9,530,450 points", "tile_sha256": tile_sha,
                   "footprints": "source/bespoke/buildings.json (DRCOG Building Roofprints 2024, outer rings only: a "
                                 "roofprint with a courtyard hole is read with the hole's returns in it)",
                   "footprints_sha256": sha(ROOT / "tracks/denver-grand-prix/source/bespoke/buildings.json")},
        "tool": {"extract_and_fit": "tools/lidar_roof_forms.py", "sha256": sha(ROOT / "tools/lidar_roof_forms.py"),
                 "heights": "tools/lidar_building_heights.py", "heights_sha256": sha(ROOT / "tools/lidar_building_heights.py"),
                 "points_npz_sha256": sha(npz), "fit_output_sha256": sha(allp),
                 "ran_on": "fetch, tile, extract and fit on the G10 under its 4 GB cap (peak 1.2 GB, 187 s); this table packed on the Mac"},
        "params": doc["params"],
        "heights_params": {k: getattr(lh, k) for k in dir(lh) if k.isupper() and k not in lh.READ_ONLY
                           and isinstance(getattr(lh, k), (int, float, list, tuple))},
        "counts": {"polygons": len(out), "by_form": dict(sorted(tally.items())),
                   "by_status": {s: sum(1 for r in out.values() if r["status"] == s) for s in sorted({str(r["status"]) for r in out.values()})},
                   "audited_but_not_planned": sorted(missing)},
        "buildings": out,
    }
    outp.write_text(json.dumps(res, indent=None, separators=(",", ":")).replace('},"drcog', '},\n"drcog') + "\n", encoding="utf-8", newline="\n")
    print(f"[pack] {len(out)} polygons -> {outp} ({outp.stat().st_size:,} bytes); by form {res['counts']['by_form']}; "
          f"{len(missing)} audited polygons are not rows of the plan")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
