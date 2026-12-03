"""Denver GP city: the whole-confirmed buildings as measured groups, one per block (2026-12-03).

    python tracks/denver-grand-prix/source/buildings/confirmed_groups.py <track-dir> check
    python tracks/denver-grand-prix/source/buildings/confirmed_groups.py <track-dir> audit <PLAYBOX's roof-levels.csv>
    python tracks/denver-grand-prix/source/buildings/confirmed_groups.py <track-dir> rows
    python tracks/denver-grand-prix/source/buildings/confirmed_groups.py <track-dir> config

A building is WHOLE-CONFIRMED when every roofprint the roofprint table (drcog.table.json) gives it reads
"flat: confirmed by both" in roof_forms.compare.json: the lidar roof fit and PLAYBOX Codex's reissued roof audit both
measured it flat, its height agrees, and it carries no hold. confirmed.declared.json says which of them stand, in which
measured group of track.config.json scenery.bespoke.blocks, and which do not and why. Nothing is decided here.

check   refuses unless (a) every declared building is whole-confirmed by the committed tables, (b) every whole-confirmed
        building is declared, left out with a reason, or the pilot's, (c) none is named twice, and (d) each config group
        of a declared block names exactly that block's buildings, file and accepted holds.
        (e) no declared building has a roofprint whose median lidar roof is outside the audit's own margin of the
        height it would stand at (see median_refusals).
audit   writes roof_audit.confirmed.json: PLAYBOX Codex's own rows for every roofprint of the declared buildings, copied
        from its reissued roof-levels.csv, which must be the pinned file (AUDIT_SHA256). That table is another agent's
        measurement and is not in this repository; this copy says so. The pilot's four rows (roof_audit.pilot.json) were
        copied by hand with the same field types; a test holds the two files to the same reading of a shared row.
rows    writes each group's rows file. Nothing is derived here: tools/measured_massing.py expected_rows gives the rows
        from the group's pinned tables, exactly as the author and the gate derive them.
config  prints the groups as they stand in track.config.json (the file is hand-formatted, so the groups are pasted in,
        not rewritten by json).
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
import measured_massing as massing  # noqa: E402

AUDIT_SHA256 = "d8e4af89a616b4c1cf21a6e4bc6a79cc4c068fe1dc3689d1b3f6a525aa50eb83"   # PLAYBOX Codex's reissue, bridge note 98
CONFIRMED = "flat: confirmed by both"
AUDIT_FILE = "source/buildings/roof_audit.confirmed.json"
AUDIT_LABEL = "roof audit (PLAYBOX Codex, reissued in the native rings, bridge note 98)"
ROWS_FILE = "source/bespoke/buildings.confirmed.{id}.json"
COLLIDER_TRI_M = 14.5        # the pilot's own value, for the same 10 m terrain grid (see the pilot group's _collider_tri_doc)
INTS = ("building_id", "n_ground", "n_single_roof", "edge_sectors_usable", "edge_sectors_raised")
FLOATS = ("stereo_height_m", "ground_z_m", "ground_p10_m", "ground_p90_m", "height_p10_m", "height_p50_m", "height_p90_m",
          "height_p95_m", "p95_minus_stereo_m", "dominant_slope_deg", "plane_inlier_share", "second_plane_slope_deg",
          "second_plane_share", "edge_rim_est_m")
TEXTS = ("verdict", "ground_ref", "roof_form", "edge_rim", "source_hold", "height_notes", "hold_or_review")
ORDER = ("building_id", "stereo_height_m", "verdict", "ground_ref", "n_ground", "ground_z_m", "ground_p10_m", "ground_p90_m",
         "n_single_roof", "height_p10_m", "height_p50_m", "height_p90_m", "height_p95_m", "p95_minus_stereo_m", "roof_form",
         "dominant_slope_deg", "plane_inlier_share", "second_plane_slope_deg", "second_plane_share", "edge_rim",
         "edge_rim_est_m", "edge_sectors_usable", "edge_sectors_raised", "source_hold", "height_notes", "hold_or_review")


def load(track: Path, rel: str):
    return json.loads((track / rel).read_text(encoding="utf-8"))


def whole_confirmed(track: Path):
    """{building id: [its roofprint keys, by object id]} for every building whose every roofprint is confirmed flat"""
    table = load(track, "source/buildings/drcog.table.json")
    verdict = {p["key"]: p["verdict"] for p in load(track, "source/buildings/roof_forms.compare.json")["polygons"]}
    by = {}
    for t in sorted(table, key=lambda t: t["object_id"]):
        by.setdefault(t["building_id"], []).append(t["key"])
    return {b: keys for b, keys in by.items() if all(verdict.get(k) == CONFIRMED for k in keys)}


def declared(track: Path):
    return load(track, "source/buildings/confirmed.declared.json")


def pinned(track: Path, rel: str):
    return massing.sha256_file(track / rel)


def authority(track: Path, buildings):
    pilot = next(g for g in load(track, "track.config.json")["scenery"]["bespoke"]["blocks"]
                 if g.get("file") == "source/bespoke/buildings.pilot.json")["authority"]
    out = {"buildings": list(buildings)}
    for k in ("table", "plan", "cache"):
        out[k] = dict(pilot[k], sha256=pinned(track, pilot[k]["file"]))
    out["audit"] = {"file": AUDIT_FILE, "sha256": pinned(track, AUDIT_FILE), "label": AUDIT_LABEL}
    for k in ("roof_fits", "roof_rule"):
        out[k] = dict(pilot[k], sha256=pinned(track, pilot[k]["file"]))
    return out


def group_of(track: Path, g):
    out = {"file": ROWS_FILE.format(id=g["id"]), "measured": True, "authority": authority(track, g["buildings"])}
    if g.get("accept_holds"):
        out["accept_holds"] = dict(g["accept_holds"])
    out["building_clear_m"] = 0.0
    out["collider_tri_m"] = COLLIDER_TRI_M
    out["_doc"] = (f"{g['where']}: every roofprint of building{'s' if len(g['buildings']) != 1 else ''} "
                   f"{', '.join(str(b) for b in g['buildings'])}, each confirmed flat by both measurements "
                   "(source/buildings/confirmed.declared.json; the tables and their meaning are the pilot group's)")
    return out


def check(track: Path):
    bad = []
    whole = whole_confirmed(track)
    dec = declared(track)
    seen = {}
    for g in dec["groups"]:
        for b in g["buildings"]:
            if b in seen:
                bad.append(f"building {b} is declared twice ({seen[b]} and {g['id']})")
            seen[b] = g["id"]
            if b not in whole:
                bad.append(f"building {b} ({g['id']}) is declared, but the tables do not confirm every roofprint of it flat")
        for k in g.get("accept_holds") or {}:
            if not any(k in whole.get(b, ()) for b in g["buildings"]):
                bad.append(f"{g['id']}: accept_holds names {k}, which is no roofprint of its buildings")
    out = {e["building"]: e["why"] for e in dec["left_out"]}
    for b, why in out.items():
        if b in seen:
            bad.append(f"building {b} is both declared and left out")
        if not isinstance(why, str) or not why.strip():
            bad.append(f"building {b} is left out with no reason")
    pilot = dec["pilot"]["building"]
    for b in sorted(whole):
        if b not in seen and b not in out and b != pilot:
            bad.append(f"building {b} is whole-confirmed but neither declared nor left out with a reason")
    for b in list(out) + [pilot]:
        if b not in whole:
            bad.append(f"building {b} is listed here but is not whole-confirmed by the tables")
    blocks = {g.get("file"): g for g in load(track, "track.config.json")["scenery"]["bespoke"]["blocks"]}
    for g in dec["groups"]:
        c = blocks.get(ROWS_FILE.format(id=g["id"]))
        if c is None:
            bad.append(f"{g['id']}: track.config.json has no measured group for {ROWS_FILE.format(id=g['id'])}")
            continue
        if c.get("authority", {}).get("buildings") != g["buildings"]:
            bad.append(f"{g['id']}: the config group declares {c.get('authority', {}).get('buildings')}, this list {g['buildings']}")
        if (c.get("accept_holds") or {}) != (g.get("accept_holds") or {}):
            bad.append(f"{g['id']}: the config group's accept_holds are not this list's")
    bad += median_refusals(track, seen)
    return bad, whole, dec


def median_margin(stereo_m: float) -> float:
    """the audit's own height margin (its audit.py: 2.5 m or 12 % of the stereo height, whichever is more)"""
    return max(2.5, 0.12 * float(stereo_m))


def median_refusals(track: Path, declared_buildings):
    """(e) no declared building has a roofprint whose MEDIAN lidar roof is outside the audit's own margin of the height it
    would stand at. The audit's verdict compares the roof returns' 95th percentile with DRCOG's stereo height, so a roof
    whose top few percent reach that height "agrees" even where the deck the lidar fit and the audit's own plane both find
    is metres lower (building 131: 86 % of the roof at 8.89 m, DRCOG 13.41 m, p95 13.18 m). Such a building stood flat at
    DRCOG's height is too tall over most of its footprint; it is left out with that reason until the higher part has an
    outline. Read from the audit copy (roof_audit.confirmed.json), which holds every roofprint of the declared buildings."""
    path = track / AUDIT_FILE
    if not path.exists():
        return []
    bad = []
    for k, r in json.loads(path.read_text(encoding="utf-8"))["rows"].items():
        if r["building_id"] not in declared_buildings or r["height_p50_m"] is None:
            continue
        d = r["height_p50_m"] - r["stereo_height_m"]
        if abs(d) > median_margin(r["stereo_height_m"]):
            bad.append(f"building {r['building_id']}: roofprint {k}'s median lidar roof is {d:+.2f} m off the "
                       f"{r['stereo_height_m']:g} m it would stand at (the audit's margin is "
                       f"{median_margin(r['stereo_height_m']):.2f} m; its 'agree' is the 95th percentile's)")
    return bad


def audit_rows(track: Path, csv_path: Path):
    raw = csv_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != AUDIT_SHA256:
        raise SystemExit(f"confirmed_groups: {csv_path.name} is not the pinned audit table (sha256 {sha}, pinned {AUDIT_SHA256})")
    want = {}
    whole = whole_confirmed(track)
    for g in declared(track)["groups"]:
        for b in g["buildings"]:
            for k in whole[b]:
                want[k] = b
    rows = {}
    for r in csv.DictReader(raw.decode("utf-8").splitlines()):
        k = r["roof_id"]
        if k not in want:
            continue
        row = {}
        for c in ORDER:
            v = r[c].strip()
            if c in INTS:
                row[c] = int(v)
            elif c in FLOATS:
                row[c] = float(v) if v != "" else None
            else:
                row[c] = v or None
        if row["building_id"] != want[k]:
            raise SystemExit(f"confirmed_groups: {k} is building {want[k]} in the roofprint table and {row['building_id']} in the audit")
        rows[k] = row
    missing = sorted(set(want) - set(rows))
    if missing:
        raise SystemExit(f"confirmed_groups: the audit has no row for {missing}")
    doc = {
        "_what": (f"{len(rows)} rows of PLAYBOX Codex's roof audit of Denver's building plan: every roofprint of the "
                  f"{len(set(want.values()))} whole-confirmed buildings stood by confirmed.declared.json, copied for their measured "
                  "groups (tools/measured_massing.py reads this as each group's pinned audit table). NOT this session's "
                  "measurement."),
        "_whose": ("PLAYBOX Codex, on the PC, 2026-12-03: the audit reissued inside DRCOG's native rings (bridge note 98, "
                   "continuity 2504). The full table (874 polygons) is not in this repository."),
        "_from": {"file": "roof-levels.csv", "sha256": AUDIT_SHA256,
                  "geometry": "DRCOG's native EPSG:6428 rings with their holes (PLAYBOX's native delivery, continuity 2497)"},
        "_made_by": "source/buildings/confirmed_groups.py audit: the CSV's own values, typed; nothing computed",
        "_method": ("As roof_audit.pilot.json's: 2020 USGS lidar inside DRCOG's 2024 polygons, natively placed; heights over a "
                    "local class-2 ground ring; a dominant plane under 5 degrees holding 58 % of the samples is flat/low-slope; "
                    "its thresholds are marked [invented] in its own method."),
        "rows": {k: rows[k] for k in sorted(rows, key=lambda k: int(k[5:]))},
    }
    (track / AUDIT_FILE).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"confirmed_groups: {len(rows)} audit rows of {len(set(want.values()))} buildings -> {AUDIT_FILE}")


def write_rows(track: Path):
    cfg = load(track, "track.config.json")
    blocks = {g.get("file"): g for g in cfg["scenery"]["bespoke"]["blocks"]}
    total = held = 0
    for g in declared(track)["groups"]:
        rel = ROWS_FILE.format(id=g["id"])
        c = blocks.get(rel)
        if c is None:
            raise SystemExit(f"confirmed_groups: track.config.json has no measured group for {rel}")
        bad = massing.check_group(c)
        rows, why = ([], []) if bad else massing.expected_rows(track, c["authority"])
        bad += why
        if bad:
            raise SystemExit(f"confirmed_groups: {rel} refused, nothing written:\n  " + "\n  ".join(bad))
        (track / rel).write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
        h = [r["key"] for r in rows if massing.hold_of(massing.check_row(r)[1])]
        total += len(rows)
        held += len(h)
        print(f"  {rel}: {len(rows)} row(s) of buildings {g['buildings']}" + (f"; held unless accepted: {h}" if h else ""))
    print(f"confirmed_groups: {total} rows written, {held} carrying a hold")


def config_text(track: Path):
    out = []
    for g in declared(track)["groups"]:
        c = group_of(track, g)
        a = c["authority"]
        lines = ["    {", f"     \"file\": {json.dumps(c['file'])},", "     \"measured\": true,", "     \"authority\": {",
                 f"      \"buildings\": {json.dumps(a['buildings'])},"]
        keys = ("table", "plan", "cache", "audit", "roof_fits", "roof_rule")
        for i, k in enumerate(keys):
            lines.append(f"      {json.dumps(k)}: {json.dumps(a[k], ensure_ascii=False)}" + ("," if i < len(keys) - 1 else ""))
        lines.append("     },")
        if c.get("accept_holds"):
            lines.append("     \"accept_holds\": {")
            items = list(c["accept_holds"].items())
            for i, (k, v) in enumerate(items):
                lines.append(f"      {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" + ("," if i < len(items) - 1 else ""))
            lines.append("     },")
        lines += ["     \"building_clear_m\": 0.0,", f"     \"collider_tri_m\": {COLLIDER_TRI_M},",
                  f"     \"_doc\": {json.dumps(c['_doc'], ensure_ascii=False)}", "    }"]
        out.append("\n".join(lines))
    return ",\n".join(out)


def main(argv):
    track, mode = Path(argv[1]), argv[2]
    if mode == "audit":
        audit_rows(track, Path(argv[3]))
    elif mode == "rows":
        write_rows(track)
    elif mode == "config":
        print(config_text(track))
    elif mode == "check":
        bad, whole, dec = check(track)
        n = sum(len(g["buildings"]) for g in dec["groups"])
        print(f"confirmed_groups: {len(whole)} whole-confirmed buildings; {n} declared in {len(dec['groups'])} groups, "
              f"{len(dec['left_out'])} left out, 1 in the pilot")
        if bad:
            raise SystemExit("confirmed_groups: refused:\n  " + "\n  ".join(bad))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
