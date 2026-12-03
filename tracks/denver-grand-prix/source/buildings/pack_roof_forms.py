"""Pack the roof forms tools/lidar_roof_forms.py fitted into the derived table this folder keeps (roof_forms.fronting.json).

    python pack_roof_forms.py <roof_forms.all.json> <points.npz> <audit roof-levels.csv> <tile sha256> roof_forms.fronting.json
            [--shift <east m> <north m> <registration.json> <registration after the shift.json>]
            [--checked <registration.json>]

--checked: the fit was run on the plan's footprints as they are (no shift), and this is footprint_registration.py's reading
of those footprints against the same lidar; it is kept in the provenance. This is the table's form since the plan took
DRCOG's native rings (2026-12-03). --shift is how the table was made before that, on a copy of the as-served footprints.

--shift: the fit was run on footprints translated by this much first (shift_footprints.py), the DECLARED registration
correction (footprint_registration.py measured it; its output before the shift and again after it are kept in the
provenance). The roof is
then measured where the lidar says the building is, and every absolute position in the table (a shed's ref_lonlat and
centroid) is moved BACK by the same vector, so the table describes each roof on the plan's own, uncorrected footprint: the
plane rides the footprint, and moves with it when the plan's positions are corrected.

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
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def meters_per_degree(lat0):
    phi = math.radians(lat0)
    return (111412.84 * math.cos(phi) - 93.5 * math.cos(3 * phi) + 0.118 * math.cos(5 * phi),
            111132.954 - 559.822 * math.cos(2 * phi) + 1.175 * math.cos(4 * phi))


def main(argv) -> int:
    shift, reg = None, None
    if "--shift" in argv:
        i = argv.index("--shift")
        shift, reg = (float(argv[i + 1]), float(argv[i + 2])), json.loads(Path(argv[i + 3]).read_text(encoding="utf-8"))
        reg_after = json.loads(Path(argv[i + 4]).read_text(encoding="utf-8"))
        del argv[i:i + 5]
    checked = None
    if "--checked" in argv:
        i = argv.index("--checked")
        checked = json.loads(Path(argv[i + 1]).read_text(encoding="utf-8"))
        del argv[i:i + 2]
    allp, npz, audit, tile_sha, outp = Path(argv[0]), Path(argv[1]), Path(argv[2]), argv[3], Path(argv[4])
    reg_after = locals().get("reg_after")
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
        if shift is not None and isinstance((r.get("fits") or {}).get("shed"), dict):
            f = r["fits"]["shed"] = dict(r["fits"]["shed"])       # back onto the plan's footprint (see the header)
            if "centroid_xy" in f:
                f["centroid_xy"] = [round(f["centroid_xy"][0] - shift[0], 2), round(f["centroid_xy"][1] - shift[1], 2)]
            if "ref_lonlat" in f:
                m_lon, m_lat = meters_per_degree(f["ref_lonlat"][1])
                f["ref_lonlat"] = [round(f["ref_lonlat"][0] - shift[0] / m_lon, 7), round(f["ref_lonlat"][1] - shift[1] / m_lat, 7)]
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
                                 "roofprint with a courtyard hole is read with the hole's returns in it)"
                                 + ("" if shift is not None else "; read as they are, with no shift"),
                   "footprints_sha256": sha(ROOT / "tracks/denver-grand-prix/source/bespoke/buildings.json")},
        "registration": (None if checked is None else {
            "_doc": "No correction is applied here. The footprints are the plan's own, which since 2026-12-03 are DRCOG's "
                    "native rings taken into the track's frame (source/buildings/native_roofprints.py); the as-served rings "
                    "stood 0.866 m west and 0.713 m north of them. 'footprint_to_lidar_m' is footprint_registration.py's "
                    "reading of these footprints against the same lidar tile: per building, the translation most lidar "
                    "returns near its outline agree with. An earlier run of this fit on a copy of the as-served footprints "
                    "moved +0.866 m east, -0.713 m north (within 8 mm of these rings at every vertex) gave the same forms "
                    "but for a handful (lidar_roof_job.md).",
            "footprint_to_lidar_m": {k: checked.get(k) for k in ("candidates", "judged", "used", "east_m", "north_m",
                                                                 "weighted_by_gain_m", "pooled_mean_agreement")},
            "check_params": checked.get("params")}) if shift is None else {
            "_doc": "DECLARED correction. The roofprints came from DRCOG's map service as WGS 84 lon / lat and sit about a "
                    "metre north-west of the lidar's roofs. The fit was run on the footprints translated by 'shift_m' "
                    "(shift_footprints.py), so each roof is read where the lidar has the building; positions in this table "
                    "are moved back by the same vector and describe the roof on the plan's own footprint. The plan's "
                    "footprints are NOT corrected here: that is a decision for the plan (PR #72), flagged in lidar_roof_job.md.",
            "shift_m": {"east": shift[0], "north": shift[1]},
            "shift_from": "the registration audits of 2026-12-03 (the Mac's and PLAYBOX Codex's, agreeing to 4 mm): DRCOG's map "
                          "service data taken as WGS 84 lon / lat stands -0.866 m east, +0.713 m north of its native EPSG:6428 "
                          "position, and the track's frame is NAD83(2011) lon / lat written as WGS 84, which the lidar and the "
                          "aerial share",
            "checked_here_by": "footprint_registration.py on the same tile: per building, the footprint translation most lidar "
                               "returns near its outline agree with",
            "footprint_to_lidar_before_m": {k: reg.get(k) for k in ("candidates", "judged", "used", "east_m", "north_m",
                                                                    "weighted_by_gain_m", "pooled_mean_agreement")},
            "footprint_to_lidar_after_m": {k: reg_after.get(k) for k in ("judged", "used", "east_m", "north_m", "weighted_by_gain_m",
                                                                         "pooled_mean_agreement")},
            "check_params": reg.get("params")},
        "tool": {"extract_and_fit": "tools/lidar_roof_forms.py", "sha256": sha(ROOT / "tools/lidar_roof_forms.py"),
                 "heights": "tools/lidar_building_heights.py", "heights_sha256": sha(ROOT / "tools/lidar_building_heights.py"),
                 "points_npz_sha256": sha(npz), "fit_output_sha256": sha(allp),
                 "ran_on": "fetch, tile, extract and fit on the G10 under its 4 GB cap (peak 1.2 GB, about 190 s a run); this table packed on the Mac"},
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
    if len(sys.argv) not in (6, 8, 11):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
