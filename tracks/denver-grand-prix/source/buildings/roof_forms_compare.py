"""The fitted roof forms (roof_forms.fronting.json) against PLAYBOX Codex's roof audit, and the rule of roof_forms_rule.md
applied. Standard library only.

    python roof_forms_compare.py <audit roof-levels.csv> [roof_forms.compare.json]

<audit roof-levels.csv> is the audit's per-polygon table as REISSUED on natively placed footprints (PLAYBOX Codex,
2026-12-02; sha256 d8e4af89a616b4c1cf21a6e4bc6a79cc4c068fe1dc3689d1b3f6a525aa50eb83); it is not in the repo, and this
refuses any other file. Its first issue (sha256 9d830940...71f956f5) read the roofs through footprints 1.12 m off the
lidar and is superseded.
The output carries, per polygon, both measurements' form, slope and fit, the audit's height verdict and hold, the verdict
under the rule and why. The audit's columns copied here are PLAYBOX Codex's numbers, not this session's.

Verdicts: "pitched: build" (R1-R5), "flat: confirmed by both", "held" (with why). The thresholds are the rule's, [invented].
"why" is every reason; "fit_why" only those that are NOT the audit's own (the fit could not measure it, no form holds it,
the two measurements disagree, the aerial look): the reasons a row's own hold does not already carry, which
tools/measured_roofs.py adds to it where this table is pinned as an authority.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT_SHA256 = "d8e4af89a616b4c1cf21a6e4bc6a79cc4c068fe1dc3689d1b3f6a525aa50eb83"
PITCHED_DEG = 5.0        # R1: the audit's own divide between low-slope and pitched
RMS_M = 0.35             # R2 [invented]
KEPT = 0.90              # R2 [invented]
N_MIN = 50               # R2 [invented]
SHED_DEG = 2.0           # R4 [invented]
FACET_DEG = 3.0          # R4 [invented]
SECOND_SHARE = 0.18      # R4: the audit's multi-facet floor
FLAT_RMS_M = 0.5         # the flat rule: tools/lidar_roof_forms.py GOOD_RMS_M
PITCHED_FORMS = ("shed", "gable_long", "gable_short", "hip")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def tool_of(r):
    """(form, slope in degrees, residual, kept share) of a fitted record"""
    f = r.get("form")
    if f is None or f in ("poor", "parts"):
        return f, None, r.get("rms_m"), None
    fit = r["fits"][f]
    if f == "flat":
        return f, 0.0, fit["rms_m"], fit["kept"]
    s = math.hypot(fit["gx"], fit["gy"]) if f == "shed" else fit["pitch"]
    return f, math.degrees(math.atan(s)), fit["rms_m"], fit["kept"]


def judge(k, r, a, looks):
    f, s, rms, kept = tool_of(r)
    pf, pv, hold = a["roof_form"], a["verdict"], a["hold_or_review"].strip()
    dom, sec, secsh = num(a["dominant_slope_deg"]), num(a["second_plane_slope_deg"]), num(a["second_plane_share"]) or 0.0
    row = {"key": k, "building_id": int(a["building_id"]), "in_plan": True, "fronting": a["fronting"] == "True",
           "tool": {"status": r.get("status"), "form": f, "slope_deg": None if s is None else round(s, 1), "rms_m": rms, "kept": kept,
                    "n_roof": r.get("n_roof")},
           "audit": {"roof_form": pf, "dominant_slope_deg": dom, "second_plane_slope_deg": sec if secsh > 0 else None,
                     "second_plane_share": secsh or None, "height_verdict": pv, "edge_rim": a["edge_rim"], "hold": hold or None}}
    why, audit_why = [], []
    if f is None:
        why.append(f"the lidar fit could not measure it ({r.get('status')})")
    elif f in ("poor", "parts"):
        why.append(f"the lidar fit is '{f}' (residual {rms} m): no single form holds it")
    if pv != "agree":
        audit_why.append(f"audit height verdict '{pv}'")
    if hold:
        audit_why.append("audit hold: " + hold)
    if f in PITCHED_FORMS and s >= PITCHED_DEG:
        if rms > RMS_M:
            why.append(f"residual {rms} m over {RMS_M}")
        if kept < KEPT:
            why.append(f"kept {kept} under {KEPT}")
        if (r.get("n_roof") or 0) < N_MIN:
            why.append(f"{r.get('n_roof')} roof points, under {N_MIN}")
        if pf not in ("pitched", "multi-facet pitched"):
            why.append(f"the audit calls it '{pf}', the tool {f} at {s:.1f} deg")
        elif f == "shed":
            if dom is None or abs(dom - s) > SHED_DEG:
                why.append(f"slopes differ: tool {s:.1f}, audit {dom} deg")
        elif dom is None or sec is None or secsh < SECOND_SHARE or abs(dom - s) > FACET_DEG or abs(sec - s) > FACET_DEG:
            why.append(f"slopes differ: tool {s:.1f}, audit planes {dom} / {sec} deg (second share {secsh})")
        if not why and not audit_why:
            look = looks.get(k)
            row["aerial_look"] = look
            if not look:
                why.append("R1-R4 pass, but the aerial has not been looked at (R5)")
            elif look["look"] != "ok":
                why.append("R1-R4 pass; the aerial holds it (R5): " + look["note"])
        verdict = "pitched: build" if not (why or audit_why) else "held"
    elif f in ("flat", "shed", "gable_long", "gable_short") and (f == "flat" or s < PITCHED_DEG):
        if pf != "flat/low-slope":
            why.append(f"the audit calls it '{pf}', the tool {f}" + ("" if f == "flat" else f" at {s:.1f} deg"))
        if rms is not None and rms > FLAT_RMS_M:
            why.append(f"residual {rms} m over {FLAT_RMS_M}")
        verdict = "flat: confirmed by both" if not (why or audit_why) else "held"
        if verdict != "held" and f == "shed":
            g = r["fits"]["shed"]
            row["low_slope_fall_m"] = round(g["high_m"] - g["low_m"], 2)
    else:
        if f == "hip":
            why.append(f"a hip under {PITCHED_DEG:g} degrees ({s:.1f}): not a form to build")
        verdict = "held"
    row["verdict"], row["why"], row["fit_why"] = verdict, "; ".join(why + audit_why) or None, "; ".join(why) or None
    return row


def main(argv) -> int:
    audit = Path(argv[0])
    if hashlib.sha256(audit.read_bytes()).hexdigest() != AUDIT_SHA256:
        raise SystemExit(f"{audit} is not the audit table this comparison is pinned to (sha256 {AUDIT_SHA256})")
    outp = Path(argv[1]) if len(argv) > 1 else HERE / "roof_forms.compare.json"
    forms = json.loads((HERE / "roof_forms.fronting.json").read_text(encoding="utf-8"))
    looks = {k: v for k, v in json.loads((HERE / "roof_forms.aerial_looks.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    rows, tally, cross = [], {}, {}
    for a in csv.DictReader(audit.open(encoding="utf-8")):
        k = a["roof_id"]
        r = forms["buildings"].get(k)
        if r is None:
            row = {"key": k, "building_id": int(a["building_id"]), "in_plan": False, "verdict": "held",
                   "why": "not a row of the plan (a held source polygon)", "fit_why": "not a row of the plan (a held source polygon)"}
        else:
            row = judge(k, r, a, looks)
            f, s, _, _ = tool_of(r)
            tc = "not measured" if f is None else f if f in ("poor", "parts", "flat") else ("pitched" if s >= PITCHED_DEG else "low-slope")
            cross.setdefault(tc, {}).setdefault(a["roof_form"], 0)
            cross[tc][a["roof_form"]] += 1
        rows.append(row)
        tally[row["verdict"]] = tally.get(row["verdict"], 0) + 1
    doc = {"_doc": "The fitted roof forms against PLAYBOX Codex's roof audit, the rule of roof_forms_rule.md applied "
                   "(roof_forms_compare.py). 'tool' is this folder's roof_forms.fronting.json (tools/lidar_roof_forms.py); "
                   "'audit' is PLAYBOX Codex's own numbers, copied for the comparison (its table is not in the repo). "
                   "'pitched: build' = R1 to R5 all hold; 'flat: confirmed by both'; everything else is held, with why.",
           "audit_table_sha256": AUDIT_SHA256, "forms_table_sha256": hashlib.sha256((HERE / "roof_forms.fronting.json").read_bytes()).hexdigest(),
           "thresholds": {"PITCHED_DEG": PITCHED_DEG, "RMS_M": RMS_M, "KEPT": KEPT, "N_MIN": N_MIN, "SHED_DEG": SHED_DEG,
                          "FACET_DEG": FACET_DEG, "SECOND_SHARE": SECOND_SHARE, "FLAT_RMS_M": FLAT_RMS_M,
                          "_doc": "[invented] here, except PITCHED_DEG and SECOND_SHARE (the audit's) and FLAT_RMS_M (the tool's)"},
           "counts": dict(sorted(tally.items())), "tool_form_against_audit_form": {k: dict(sorted(v.items())) for k, v in sorted(cross.items())},
           "polygons": rows}
    outp.write_text(json.dumps(doc, indent=None, separators=(",", ":")).replace('},{"key"', '},\n{"key"') + "\n", encoding="utf-8", newline="\n")
    print(f"[compare] {len(rows)} polygons: {doc['counts']}")
    for t, v in doc["tool_form_against_audit_form"].items():
        print(f"   tool {t:13} | audit {v}")
    for r in rows:
        if r["verdict"] == "pitched: build":
            print(f"   BUILD {r['key']} building {r['building_id']}: {r['tool']['form']} {r['tool']['slope_deg']} deg, residual {r['tool']['rms_m']} m")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
