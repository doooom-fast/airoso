"""Denver GP city (2026-12-03): the whole-confirmed buildings as measured groups, one per block.

A building is whole-confirmed when every roofprint the roofprint table gives it reads "flat: confirmed by both" in
roof_forms.compare.json. tracks/denver-grand-prix/source/buildings/confirmed.declared.json says which stand and which do
not; confirmed_groups.py checks that list against the pinned tables. These tests hold the committed files to it: nothing is
declared that the tables do not confirm, none of the forty is silently missing, every group's rows are the rows its pinned
tables give, and nothing stands on a hold without its reason.

Plain ``test_*`` for tests/run_tests.py.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import measured_massing as mm  # noqa: E402

DENVER = ROOT / "tracks" / "denver-grand-prix"
PILOT = "source/bespoke/buildings.pilot.json"


def _maker():
    spec = importlib.util.spec_from_file_location("confirmed_groups", DENVER / "source/buildings/confirmed_groups.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _cfg():
    return json.loads((DENVER / "track.config.json").read_text(encoding="utf-8"))


def _groups():
    return [g for g in _cfg()["scenery"]["bespoke"]["blocks"] if g.get("file") != PILOT]


def test_the_forty_are_all_accounted_for_and_nothing_else_is_declared():
    cg = _maker()
    bad, whole, dec = cg.check(DENVER)
    assert bad == []
    declared = [b for g in dec["groups"] for b in g["buildings"]]
    left = [e["building"] for e in dec["left_out"]]
    assert len(whole) == 40 and len(declared) == 29 and len(set(declared)) == 29
    assert sorted(declared + left + [dec["pilot"]["building"]]) == sorted(whole)
    # the ten that do not stand, and the kind of reason each has
    why = {e["building"]: e["why"] for e in dec["left_out"]}
    assert sorted(why) == [9, 131, 330, 7458, 8651, 12359, 12535, 330857, 330860, 334592]
    assert "overlaps the built road" in why[9] and "hole" in why[330] and "LOWER roof" in why[330857]
    assert "'shingle'" in why[330860] and "raised rim" in why[334592]
    # two the house-seat gate read as sunken in the first build of this branch: the source's one ground figure for the
    # building is over a metre under the built (and the lidar's) ground; they stay out until that is settled, not waved through
    assert all("house-seat gate" in why[b] and "limit 1.0 m" in why[b] for b in (12359, 12535))
    # three whose flat roof the lidar puts metres under DRCOG's height (see the median test below)
    assert all("95th percentile" in why[b] and "median" in why[b] for b in (131, 7458, 8651))


def test_a_building_the_tables_do_not_confirm_cannot_be_declared():
    cg = _maker()
    whole = cg.whole_confirmed(DENVER)
    # building 96 (the pilot's held one: its roof form is unresolved) is not whole-confirmed, and neither is one with a
    # single roofprint held among confirmed ones
    assert 96 not in whole and 173 in whole and whole[173] == ["drcog188", "drcog189", "drcog190"]
    compare = json.loads((DENVER / "source/buildings/roof_forms.compare.json").read_text(encoding="utf-8"))["polygons"]
    verdict = {p["key"]: p["verdict"] for p in compare}
    for b, keys in whole.items():
        assert all(verdict[k] == cg.CONFIRMED for k in keys), b


def test_every_group_is_measured_pinned_and_holds_exactly_its_tables_rows():
    cg = _maker()
    dec = cg.declared(DENVER)
    groups = {g["file"]: g for g in _groups()}
    assert sorted(groups) == sorted(cg.ROWS_FILE.format(id=g["id"]) for g in dec["groups"]) and len(groups) == 22
    total = accepted = 0
    for g in dec["groups"]:
        c = groups[cg.ROWS_FILE.format(id=g["id"])]
        assert c["measured"] is True and mm.check_group(c) == [], g["id"]
        auth = c["authority"]
        assert auth["buildings"] == g["buildings"] and auth["audit"]["file"] == cg.AUDIT_FILE
        for n in mm.AUTHORITY_TABLES + mm.AUTHORITY_ROOFS:
            assert mm.sha256_file(DENVER / auth[n]["file"]) == auth[n]["sha256"], (g["id"], n)
        expected, why = mm.expected_rows(DENVER, auth)
        assert why == [], (g["id"], why)
        rows = json.loads((DENVER / c["file"]).read_text(encoding="utf-8"))
        assert mm.compare_rows(rows, expected) == [], g["id"]
        assert sorted({r["building"] for r in rows}) == sorted(g["buildings"])
        checked = [mm.check_row(r)[1] for r in rows]
        acc = mm.accepted(c)
        assert acc == (g.get("accept_holds") or {}) and mm.stale_acceptances(checked, c) == []
        for r in checked:
            assert r["roof_form"] == "flat" and "roof_rim_m" not in r and "hold" not in r, r["key"]
            assert r["frame"]["served_as"] == "track-frame", r["key"]
            held = mm.hold_of(r)
            # the only hold any of these rows carries is a hole, and only where the config says why it is accepted
            assert (held is None) == (r["key"] not in acc), r["key"]
            if held:
                assert "hole" in held and "footprint_holes_lonlat" in r and "taller" in acc[r["key"]]
                accepted += 1
        assert c["building_clear_m"] == 0.0 and c["collider_tri_m"] == 14.5
        total += len(rows)
    assert total == 68 and accepted == 2


def test_an_accepted_hole_is_one_a_taller_roof_of_the_same_building_fills():
    table = {t["key"]: t for t in json.loads((DENVER / "source/buildings/drcog.table.json").read_text(encoding="utf-8"))}
    for g in _groups():
        for key, why in (g.get("accept_holds") or {}).items():
            filler = next(w for w in why.replace("(", " ").split() if w.startswith("drcog") and w != key)
            assert table[filler]["building_id"] == table[key]["building_id"], key
            assert table[filler]["drcog_height_m"] > table[key]["drcog_height_m"], key


def test_the_audit_table_is_playboxs_reissue_typed_as_the_pilots_is():
    cg = _maker()
    audit = json.loads((DENVER / cg.AUDIT_FILE).read_text(encoding="utf-8"))
    pilot = json.loads((DENVER / "source/buildings/roof_audit.pilot.json").read_text(encoding="utf-8"))
    assert audit["_from"]["sha256"] == cg.AUDIT_SHA256 == pilot["_from"]["sha256"]
    assert "PLAYBOX Codex" in audit["_whose"] and "NOT this session's measurement" in audit["_what"]
    assert len(audit["rows"]) == 68
    shape = next(iter(pilot["rows"].values()))
    for k, r in audit["rows"].items():
        assert list(r) == list(shape), k                                    # the same fields in the same order
        for c in cg.INTS:
            assert type(r[c]) is int, (k, c)
        for c in cg.FLOATS:
            assert r[c] is None or type(r[c]) is float, (k, c)
        assert r["verdict"] == "agree" and r["roof_form"] == "flat/low-slope" and r["edge_rim"] != "supported raised rim", k
        assert r["source_hold"] is None and r["hold_or_review"] is None, k
    # no roofprint is in both tables: the pilot's building is not repeated here
    assert not set(audit["rows"]) & set(pilot["rows"])


def test_the_chain_syncs_every_rows_file_and_binds_every_roof_class():
    cg = _maker()
    cfg, ship = _cfg(), json.loads((DENVER / "ship.json").read_text(encoding="utf-8"))
    ovr = {k.upper(): v for k, v in cfg["texture_overrides"].items()}
    classes = set()
    for g in _groups():
        assert g["file"] in ship["sync_in"]["required"], g["file"]
        classes |= {r["roof"] for r in json.loads((DENVER / g["file"]).read_text(encoding="utf-8"))}
    assert cg.AUDIT_FILE in ship["sync_in"]["required"]
    assert classes == {"white", "tan", "dark"}
    rows = {"ROOFTOP_" + c.upper() for c in classes}
    assert mm.roof_refusals(rows, ovr) == []
    for row in rows:
        rel = ovr[row]["diffuse"]
        assert rel in ship["sync_in"]["assets"] and (ROOT / rel).exists(), row


def test_no_stood_roof_has_its_median_outside_the_audits_own_margin():
    """The audit's "agree" is its 95th percentile against DRCOG's height. Building 131's roof agreed that way with 86 % of
    it 4.5 m lower, and the first build of this branch stood it 4.5 m too tall beside the lap. The declaration check now
    reads the median too, with the audit's own margin (2.5 m or 12 %)."""
    cg = _maker()
    dec = cg.declared(DENVER)
    stood = {b for g in dec["groups"] for b in g["buildings"]}
    assert cg.median_refusals(DENVER, stood) == []
    assert cg.median_margin(13.41) == 2.5 and abs(cg.median_margin(64.92) - 7.7904) < 1e-9
    # the pilot's building stands inside the same margin
    for k, r in json.loads((DENVER / "source/buildings/roof_audit.pilot.json").read_text(encoding="utf-8"))["rows"].items():
        if r["building_id"] == dec["pilot"]["building"]:
            assert abs(r["height_p50_m"] - r["stereo_height_m"]) <= cg.median_margin(r["stereo_height_m"]), k
    # control: building 131's own numbers are refused, a tower's 3 m parapet is not, and an undeclared building is not read
    with tempfile.TemporaryDirectory() as tmp:
        track = Path(tmp)
        (track / "source/buildings").mkdir(parents=True)
        rows = {"drcog143": {"building_id": 131, "stereo_height_m": 13.41, "height_p50_m": 8.84},
                "drcog7365": {"building_id": 7388, "stereo_height_m": 64.92, "height_p50_m": 61.865},
                "drcog8668": {"building_id": 8651, "stereo_height_m": 25.3, "height_p50_m": 21.363}}
        (track / cg.AUDIT_FILE).write_text(json.dumps({"rows": rows}), encoding="utf-8")
        bad = cg.median_refusals(track, {131, 7388})
        assert len(bad) == 1 and "building 131" in bad[0] and "-4.57 m" in bad[0] and "95th percentile" in bad[0]
        assert len(cg.median_refusals(track, {131, 7388, 8651})) == 2
        assert cg.median_refusals(track, {7388}) == []
