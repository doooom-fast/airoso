"""Denver GP: give a measured-massing row its MEASURED pitched roof, where roof_forms_rule.md lets one be built.

    python tracks/denver-grand-prix/source/buildings/pitched_rows.py <rows.json> [<out.json>]

<rows.json> is a file of rows written by measured_rows.py. A row whose key has the verdict "pitched: build" in
roof_forms.compare.json gets, from roof_forms.fronting.json (tools/lidar_roof_forms.py on the 2020 lidar):

  roof_form          "shed" or "gable" (the fit's gable_long / gable_short)
  roof_fit           the fit's own numbers (tools/measured_roofs.py FIT_KEYS), nothing added
  ground_navd88_m    the LIDAR ground the fit's heights are over (its ground_m), in place of DRCOG's common lowest ground
  wall_h_m           the fitted roof's lowest height over the ring (the eave), in place of DRCOG's highest point
  roof_form_source   both measurements and the aerial look, with the residual
  hold               removed ONLY where its one reason was the roof's form; any other reason stays and still holds the row

Every other row, and every other key, is written back unchanged. A row with any other verdict is never given a roof here.
Standard library only.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pitched(row, fit, cmp_row):
    """the row with its measured pitched roof (see the header); raises where the tables do not carry what a row needs"""
    form = fit["form"]
    f = fit["fits"][form]
    out = dict(row)
    if form == "shed":
        out["roof_form"] = "shed"
        out["roof_fit"] = {"ref_lonlat": f["ref_lonlat"], "h_m": f["h_c_m"], "gx": f["gx"], "gy": f["gy"], "low_m": f["low_m"],
                           "high_m": f["high_m"], "rms_m": f["rms_m"], "kept": f["kept"], "n_roof": fit["n_roof"]}
        low, slope = f["low_m"], math.degrees(math.atan(math.hypot(f["gx"], f["gy"])))
    elif form in ("gable_long", "gable_short"):
        out["roof_form"] = "gable"
        out["roof_fit"] = {"ridge_axis": "short" if form == "gable_short" else "long", "ridge_m": f["ridge_m"], "eave_m": f["eave_m"],
                           "pitch": f["pitch"], "rms_m": f["rms_m"], "kept": f["kept"], "n_roof": fit["n_roof"]}
        low, slope = f["eave_m"], math.degrees(math.atan(f["pitch"]))
    else:
        raise SystemExit(f"{row['key']}: a {form} is not a form tools/measured_roofs.py stands")
    a = cmp_row["audit"]
    out["ground_navd88_m"] = fit["ground_m"]
    out["wall_h_m"] = low
    out["roof_form_source"] = (
        f"tools/lidar_roof_forms.py on the 2020 USGS lidar (source/buildings/roof_forms.fronting.json): {form}, {slope:.1f} deg, "
        f"residual {f['rms_m']} m over {fit['n_roof']} roof points, {f['kept']:.0%} kept; heights over the lidar ground "
        f"{fit['ground_m']} m NAVD88. Agreed by the roof audit (PLAYBOX Codex): {a['roof_form']}, planes at "
        f"{a['dominant_slope_deg']}" + (f" / {a['second_plane_slope_deg']}" if a.get("second_plane_slope_deg") is not None else "")
        + f" deg, height verdict {a['height_verdict']}. 2022 aerial: {cmp_row['aerial_look']['note']}. "
        "Rule: source/buildings/roof_forms_rule.md, R1 to R5.")
    hold = out.get("hold")
    if hold and all("roof form" in part.lower() or "not flat" in part.lower() for part in hold.split(";")):
        out.pop("hold")
    return out


def main(argv) -> int:
    src = Path(argv[0])
    dst = Path(argv[1]) if len(argv) > 1 else src
    fits = json.loads((HERE / "roof_forms.fronting.json").read_text(encoding="utf-8"))["buildings"]
    verdicts = {r["key"]: r for r in json.loads((HERE / "roof_forms.compare.json").read_text(encoding="utf-8"))["polygons"]}
    rows, n = [], 0
    for row in json.loads(src.read_text(encoding="utf-8")):
        v = verdicts.get(row["key"])
        if v and v["verdict"] == "pitched: build":
            row = pitched(row, fits[row["key"]], v)
            n += 1
            print(f"[pitched] {row['key']}: {row['roof_form']}, walls {row['wall_h_m']} m over {row['ground_navd88_m']} m"
                  + (f"; still held: {row['hold']}" if row.get("hold") else ""))
        rows.append(row)
    dst.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"[pitched] {len(rows)} row(s), {n} given a measured pitched roof -> {dst}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
