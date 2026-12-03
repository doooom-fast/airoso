#!/usr/bin/env bash
# The ship chain for any track — draft -> author -> ship -> gate -> install, one command, exits nonzero on any gate.
#
#   bash tools/ship_track.sh <track> [--no-install] [--skip-blend] [--force-install] [--dry-run] [--draft-only] [--from <step>]
#
# V3-PLAN P1 (tracks/lookout-lariat/V3-PLAN.md, "a ship chain that isn't San Diego"). tools/ship_sd.sh stays
# San Diego's chain of record (test_ship_sd_chain.py / test_engine_july_snapshot.py pin it; re-synced here after
# ledger 0046, 2026-10-12); this is the same chain with the track taken out of the script and put in
# tracks/<track>/ship.json.
#
# THE CLOSED VOCABULARY. ship.json (read and validated by tools/ship_track_spec.py) names WHICH steps run and
# in what order, per phase; it never says HOW. Every step name is a function written below, named
# <phase>_<step>; a name with no function exits 2 before any file is touched. Nothing from ship.json is ever
# executed: values reach this script as plain key<TAB>value lines (strict patterns, no eval, no bash -c, no
# command substitution on a value), and are used only as step names, relative paths and printed text.
#   draft  : steps --skip-blend skips (the engine draft and the scripted authoring that edit loop.blend)
#   author : steps every ship runs (layout dummies; the race furniture, idempotent — only when a layout
#            declares race_furniture; a config that declares one and a ship.json without the race author
#            step exits 2)
#   prep   : exactly prep, split (the --dry-run stop is right after the split)
#   ship   : exports, AI, packer, map, trees
#   gate   : the gates on the BUILT kn5 (every per-layout verdict file is removed first)
#
# Copied verbatim from tools/ship_sd.sh: set -euo pipefail; --python-exit-code 1 on every Blender call (a Python
# exception inside --python otherwise exits 0 and the chain ships what the last run left); absolute paths only;
# scratch isolation (SHIP_PROJ: a scratch project never syncs back and never installs); refusal to work inside
# airoso; --dry-run / --skip-blend / --force-install; the race layouts' own gates are never forced; refusal to
# install while Assetto Corsa runs (Content Manager may stay open — Kevin 2026-10-27); the previous install parked in
# $ARCHIVE/<stamp>/ (never a _prev beside it in content/tracks).
#
# Per track, from data, never from this script:
#   tracks/<track>/ship.json        workshop root + project folder, the steps, what syncs in and out, the
#                                   installed name prefix (tools/ship_track_spec.py has the schema); sync_in.seed
#                                   (opt-in, ledger 0099): files copied only into a project that lacks them — a
#                                   seeded loop.blend lets an EMPTY workshop resume with --skip-blend
#   track.config.json slug          every file name inside (<slug>.kn5, <slug>_race.kn5, ...)
#   track.config.json install_folder  the folder the install writes under content/tracks (plan A11)
#   track.config.json layouts[]     every per-layout step; race stages run only for race_furniture layouts
#   track.config.json layouts[].lap a race layout on its own LAP (ledger 0054, race.laps.<lap>; ported from tools/ship_sd.sh's
#                                   LAP_IDS blocks 2026-11-04): its common race kn5 <slug>_race_<lap>.kn5, its declaration
#                                   data/barrier_bands.<lap>.json, verify_race --lap; with no lap every step is as before
#
# THE ENGINE. The prep / exporter / spawn builder run from engine-july (SD's build of record, pinned by
# tracks/san-diego-lake-murray/engine-july-snapshot) ONLY when the track is san-diego-lake-murray; every other
# track runs airoso's own scripts/ac/ - unless its ship.json declares "engine": "lm-v4" (ledger 0078, Kevin 2026-11-03: "Lake
# Murray v4 should be what we build the rest from"), which builds it exactly as San Diego is built: engine-july for the
# prep / exporter / spawn builder and San Diego's loop assembler (below). As in tools/ship_sd.sh, ENG=<dir> points that
# engine at a scratch COPY of engine-july (a change rehearsed before it is mirrored, recorded in the snapshot's
# PENDING-MIRROR.md5), or at the snapshot itself plus assets/textures (tracks/san-diego-lake-murray/engine-july-snapshot,
# the canonical v4 engine); it means nothing for a track on airoso's engine.
#
# SAN DIEGO'S ASSEMBLER runs from airoso's tracks/<track>/scripts-v021 (the tooling of record), registered as the
# `scripts` package inside Blender (V021_SHIM, as tools/ship_sd.sh) so its `from scripts.geometry import ...` can
# resolve neither to airoso's engine nor to anything beside the project. A track with "engine": "lm-v4" and no
# scripts-v021 of its own runs San Diego's (tracks/san-diego-lake-murray/scripts-v021), never a per-track copy: the
# assembler must stay at <airoso>/tracks/<x>/scripts-v021/blender/ (it loads airoso's terrain_tiers.py by parents[4]).
#
# --skip-blend    resume from the authored loop.blend (skips the draft phase; the author phase still runs).
# --dry-run       stop right after the prep + split: nothing exported, synced back or installed. Pair with
#                 SHIP_PROJ=<scratch copy>. With no loop.blend and no draft step that can build one (or with
#                 --skip-blend), the chain stops before anything runs: "no blend yet" (exit 0 on a dry run,
#                 1 on a real one).
# --draft-only    sync the inputs and run the draft phase's DATA steps (route, paint centreline, config remap,
#                 their gates, elevation, projection, widths, the draft mesh; a network's graph, classes,
#                 elevation and mesh), stopping at the first step that needs Blender;
#                 nothing synced back, nothing installed.
# --from <step>   resume: every draft / author / prep / ship step BEFORE the named one is skipped (printed as skipped),
#                 the named step and everything after it run, and EVERY gate runs — a gate name is refused, as is
#                 --from with --skip-blend or --draft-only (its own resume rules). The sync-in still runs first (an
#                 edited config reaches the workshop). The skipped steps' outputs are whatever the last run left in the
#                 workshop: `--from split` re-splits the prepped blender/<slug>.blend (ledger 0060, 2026-10-29: the
#                 Exotics draft + prep is 22 minutes the split's fix did not need to repeat), `--from export_road`
#                 re-exports the last split, `--from verify_kn5` re-judges the last export.
# --force-install as tools/ship_sd.sh: install RED when the caller asserts no gate metric is worse than the
#                 reference; never covers a race layout red on its own gates or a no_route input error.
# SHIP_PROJ=<dir> run against a scratch copy of the workshop project (ABSOLUTE, outside airoso): builds, exports
#                 and gates into it, then SKIPS the sync-back and the install.
# SHIP_SPEC=<f>   use another ship.json (tests, rehearsals): the run is then a rehearsal — never synced back,
#                 never installed, whatever SHIP_PROJ says.
# AIROSO=<dir>    the airoso checkout whose tools/ and scripts/ run (default: the main checkout).
# ENG=<dir>       San Diego only: the engine-july tree the prep / exporter / spawn builder run from (default: the
#                 real one) — a scratch COPY to rehearse an engine-july change before it is mirrored.
# STREET_AI=draft|july  the street layouts' AI line; july needs ship.json street_ai_july (SD only).
# SHIP_VARIANT=<id>  one of track.config.json drive1_variants (the Lariat's D4 builds, V3-PLAN; unset = the config as
#                 written). Checked before anything is touched; the variant's road_profile.verge_m is written into the
#                 WORKSHOP copy of the config (the draft's mesh reads it: build_mesh's shoulder band), its install_folder /
#                 ui_name_prefix replace the run's; the draft must run in full in that invocation (no --skip-blend, no
#                 --from: a loop.blend drafted for the other edge is never prepped); the run never syncs back.
set -euo pipefail
export PYTHONUTF8=1
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && { pwd -W 2>/dev/null || pwd; })"   # the repo this script lives in
AIROSO="${AIROSO:-$_here}"   # AIROSO overrides (a worktree, a frozen copy run from a scratch folder)
# the MAIN checkout (git's common dir), never a workshop, whatever AIROSO points at; the repo moved off
# C:/Users/Owner/Documents/GitHub/airoso to D:/k10/airoso on 2026-11-03, so no path is spelled out here
AIROSO_MAIN="$(git -C "$AIROSO" rev-parse --path-format=absolute --git-common-dir 2>/dev/null | sed 's#/\.git$##')"
AIROSO_MAIN="${AIROSO_MAIN:-$AIROSO}"
BL="C:/Program Files/Blender Foundation/Blender 4.2/blender.exe"
AC="D:/SteamLibrary/steamapps/common/assettocorsa/content/tracks"
ARCHIVE="D:/k10-track-archive"   # old installs live here, never in content/tracks (Kevin 2026-10-11: "clear old versions")
STREET_AI="${STREET_AI:-draft}"
VARIANT="${SHIP_VARIANT:-}"
case "$STREET_AI" in draft|july) ;; *) echo "STREET_AI must be draft or july, got '$STREET_AI'"; exit 2;; esac
TRACK=""; INSTALL=1; SKIP_BLEND=0; FORCE=0; DRY=0; DRAFT_ONLY=0; FROM=""; WANT_FROM=0
for a in "$@"; do
  if [ "$WANT_FROM" = 1 ]; then FROM="$a"; WANT_FROM=0; continue; fi
  case "$a" in
  --no-install) INSTALL=0;; --skip-blend) SKIP_BLEND=1;; --force-install) FORCE=1;; --dry-run) DRY=1;;
  --draft-only) DRAFT_ONLY=1;;
  --from) WANT_FROM=1;;
  -*) echo "unknown flag: $a"; exit 2;;
  *) if [ -z "$TRACK" ]; then TRACK="$a"; else echo "one track per run (got '$TRACK' and '$a')"; exit 2; fi;;
esac; done
[ "$WANT_FROM" = 0 ] || { echo "--from needs a step name (the draft / author / prep / ship step to resume at)"; exit 2; }
[ -n "$TRACK" ] || { echo "usage: bash tools/ship_track.sh <track> [--no-install] [--skip-blend] [--force-install] [--dry-run] [--draft-only] [--from <step>]"; exit 2; }
case "$TRACK" in ""|-*|*[!a-z0-9-]*) echo "track '$TRACK' is not a track folder name"; exit 2;; esac
if [ "$DRAFT_ONLY" = 1 ] && [ "$SKIP_BLEND" = 1 ]; then echo "--draft-only runs the draft; --skip-blend skips it"; exit 2; fi
if [ -n "$FROM" ]; then
  case "$FROM" in *[!a-z0-9_]*) echo "--from '$FROM' is not a step name"; exit 2;; esac
  if [ "$DRAFT_ONLY" = 1 ] || [ "$SKIP_BLEND" = 1 ]; then echo "--from resumes at a step; --draft-only and --skip-blend have their own resume rules — one of the three"; exit 2; fi
fi
if [ "$DRY" = 1 ] || [ "$DRAFT_ONLY" = 1 ]; then INSTALL=0; fi
SRC="$AIROSO/tracks/$TRACK"
[ -d "$SRC" ] || { echo "no track folder $SRC"; exit 2; }
SPEC="${SHIP_SPEC:-$SRC/ship.json}"
if [ -n "${SHIP_SPEC:-}" ]; then REHEARSAL=1; else REHEARSAL=0; fi
[ -f "$SPEC" ] || { echo "no ship.json for $TRACK ($SPEC)"; exit 2; }
# the engine the prep / exporter / spawn builder run from: decided once ship.json is read (its optional "engine" key)
ENGINE=""

step() { echo; echo "=================== $1"; }
# bl_filtered <grep BRE> <blender args...>: a Blender step's output filtered to its own lines (as `2>&1 | grep` did), and
# on a failure its error output too, which a prefix filter can hide (2026-11-23: the lm_pads step's filter hid draft_pads'
# "[pads] the outline crosses itself through a seam row", so Sand Creek 0.2.9's rehearsal log ended on the last [lm-pads]
# line with EXIT 1 and no cause). stderr is kept apart: a SystemExit's message goes there unbuffered, ahead of the
# buffered stdout, so a tail of the merged output missed it. Blender's own start-up noise is left out. Returns Blender's status
bl_filtered() {
  local pat="$1"; shift
  local out err rc=0
  out="$(mktemp)"; err="$(mktemp)"
  "$BL" "$@" > "$out" 2> "$err" || rc=$?
  cat "$out" "$err" | grep "$pat" || true
  if [ "$rc" -ne 0 ]; then
    echo "[step] FAILED (exit $rc); its error output:"
    grep -v "^Read prefs\|^Read blend\|^register_class\|^Warning: '.*' does not contain\|^Blender \|^$" "$err" | tail -12 || true
  fi
  rm -f "$out" "$err"
  return "$rc"
}
pyq() { (cd "$AIROSO" && python -c "$@"); }
# a python that imports every module named, for the plain-python steps that need numpy (ledger 0092: tools/lidar_ground_patch.py
# --npz, numpy; tools/plan_grassfx_aerial.py's refined path, numpy + PIL; the PC's system python has no numpy, and Milford
# 0.1.13's rehearsals stopped on both, 2026-11-20): $AIROSO_NUMPY_PY first, then `python`, the first that imports them all;
# none = return 1. (scripts.elevation.network_elev, the network chain's, is left on plain python: it needs more than numpy)
py_with() {
  local c
  for c in "${AIROSO_NUMPY_PY:-}" python; do
    [ -n "$c" ] || continue
    if "$c" -c "import $(IFS=,; printf '%s' "$*")" >/dev/null 2>&1; then printf '%s' "$c"; return 0; fi
  done
  return 1
}
numpy_py() { py_with numpy; }
no_race() { echo; echo "(no race layout declared: $1 skipped)"; }
# run_step <phase> <step>: the phase's function — with --from, skipped (and said so) until the named step is reached.
# The gates never go through here: every gate runs on every run, whatever --from says.
FROM_REACHED=0
run_step() {
  local phase="$1" n="$2"
  if [ -n "$FROM" ] && [ "$FROM_REACHED" = 0 ]; then
    if [ "$n" = "$FROM" ]; then FROM_REACHED=1; else echo "(--from $FROM: $phase $n skipped — the workshop keeps the last run's output)"; return 0; fi
  fi
  "${phase}_$n"
}

# =============================================================================================================
# THE VOCABULARY. One function per step name; ship.json picks from these and nothing else.
# =============================================================================================================

# --- draft: the route data (Lariat P2; tools run from airoso on "$PROJ") -------------------------------------
draft_gps() {
  step "draft: route centreline (scripts.gps.centerline -> data/centerline.geojson; by source.type: the OSM line, the KML route, or the traced / recorded track)"
  # the gps stage overwrites data/centerline.geojson with the OSM line. A paint centreline there is the line the
  # config's vertex indices and stations point into (track.config.json centerline_frame): keep it as
  # data/centerline.previous.geojson first, so tools/remap_centreline_config.py can map the config from it
  if pyq "import json,sys
f=next(f for f in json.load(open(sys.argv[1],encoding='utf-8'))['features'] if (f.get('properties') or {}).get('kind')=='full')
sys.exit(0 if 'paint_centreline' in (f.get('properties') or {}) else 1)" "$PROJ/data/centerline.geojson" 2>/dev/null; then
    cp "$PROJ/data/centerline.geojson" "$PROJ/data/centerline.previous.geojson"
    echo "kept the paint centreline as data/centerline.previous.geojson (the config's frame)"
  fi
  (cd "$AIROSO" && python -m scripts.gps.centerline "$PROJ")
}
draft_paint_centreline() {
  step "draft: paint centreline (tools/paint_centreline.py: the OSM line moved onto the traced paint, the climb at 1 m)"
  (cd "$AIROSO" && python tools/paint_centreline.py "$PROJ")
}
draft_remap_config() {
  step "draft: re-derive the config's vertices and stations onto the new line (tools/remap_centreline_config.py --write)"
  (cd "$AIROSO" && python tools/remap_centreline_config.py "$PROJ" --write)
}
draft_verify_centreline_paint() {
  step "gate: the centreline against the paint (tools/verify_centreline_paint.py: paint, curvature, topology, seam — hard)"
  (cd "$AIROSO" && python tools/verify_centreline_paint.py "$PROJ")
}
draft_route_oneway_check() {
  step "gate: no layout drives a one-way against its arrows outside its declared stretches (tools/route_oneway_check.py, hard)"
  (cd "$AIROSO" && python tools/route_oneway_check.py "$PROJ")
}
draft_elev() {
  step "draft: corridor elevation (scripts.elevation.heightfield, USGS 3DEP)"
  (cd "$AIROSO" && python -m scripts.elevation.heightfield "$PROJ")
}
draft_project() {
  step "draft: projection into the loop frame (scripts.geometry.projection)"
  (cd "$AIROSO" && python -m scripts.geometry.projection "$PROJ")
}
draft_widths() {
  step "draft: per-vertex OSM widths (scripts.gps.widths_from_osm)"
  (cd "$AIROSO" && python -m scripts.gps.widths_from_osm "$PROJ")
}
draft_aerial() {
  step "draft: aerial trace -> data/centerline.geojson (scripts.aerial.build_aerial: the asphalt off the georeferenced image; source.control_points, source.trace_px)"
  (cd "$AIROSO" && python -m scripts.aerial.build_aerial "$PROJ")
}
draft_profile() {
  step "draft: the road heights the fixes carry (their ele) onto the projected line (tools/profile_from_fixes.py; fixes without ele = no-op)"
  (cd "$AIROSO" && python tools/profile_from_fixes.py "$PROJ")
}
draft_grid() {
  step "draft: the free roam's street grid from real OSM ways (tools/grid_connectors.py: route.grid -> data/connectors.local.json; 3DEP cached; none declared = no-op)"
  (cd "$AIROSO" && python tools/grid_connectors.py "$PROJ")
}
draft_mesh() {
  # the engine's draft geometry — road ribbon, kerbs, verge, the walls the data asks for, the ground — is the underlay's
  # input (fleet/REALISM.md §2 Job 1: the engine prepares truth, regenerable and unprecious). No furniture: build_env is
  # never a draft step (V3-PLAN P2 step 6)
  step "draft: the engine's draft geometry -> data/track.obj (scripts.geometry.build_mesh: 1ROAD / 1KERB / 1WALL / 1GRASS, no furniture)"
  # a gate centreline left by the last run's kn5_to_gate_obj belongs to THAT kn5's OBJ, and drive_test prefers it over
  # the engine's finished_centerline: a drive_test on this draft's track.obj would walk the old line (ledger 0060)
  rm -f "$PROJ/data/gate_centerline.json"
  (cd "$AIROSO" && python -m scripts.geometry.build_mesh "$PROJ")
}
# --- draft: a road NETWORK (source.type osm-network / kml-network; ONE-CHAIN §4 row 8) -------------------------
# the freeroam network draft that scripts/build_network.sh ran as its net -> classify -> elev -> mesh stages, as chain
# steps: a branching graph (both carriageways, every ramp and connector) instead of one ordered centreline, so it has
# its own elevation and mesh modules. No furniture: build_network_env is never a draft step (the chain's draft is
# geometry only, V3-PLAN P2 step 6). network_mesh writes data/track.obj, the underlay's input, unchanged.
draft_net() {
  step "draft: road network graph (scripts.gps.network: Overpass source.highways in source.bbox, mainlines held to source.refs -> data/network.geojson)"
  (cd "$AIROSO" && python -m scripts.gps.network "$PROJ")
}
draft_classify() {
  step "draft: network edge classes (scripts.gps.classify: OSM class, ref, lanes, layer, ramp -> width per edge, into data/network.geojson)"
  (cd "$AIROSO" && python -m scripts.gps.classify "$PROJ")
}
draft_network_elev() {
  step "draft: network elevation (scripts.elevation.network_elev, USGS 3DEP along every edge + the terrain grid -> data/network.elevation.json, data/heightfield.npy)"
  (cd "$AIROSO" && python -m scripts.elevation.network_elev "$PROJ")
}
draft_network_mesh() {
  step "draft: the network's draft geometry -> data/track.obj (scripts.geometry.build_network_mesh: 1ROAD / 1WALL / 1RUNOFF / 1GRASS tiles, OSM-layer flyover decks, no furniture)"
  (cd "$AIROSO" && python -m scripts.geometry.build_network_mesh "$PROJ")
}
# >>> NETWORK REFERENCE LINE (2026-11-01, tracks/san-diego-freeway): one block — this function — plus the one name
# network_reference added to is_data_step's network row (the --draft-only data steps). A road network's ship phase walks ONE declared
# real mainline (track.config.json network.reference_line); scripts.geometry.network_reference resolves it from the
# draft's own edges and writes data/centerline.local.json, finished_centerline.json (frame "mesh …"), dummies.json
# (grid at the start, AC_TIME_0 at the finish: L11) and network.reference.json (every built edge it does NOT judge).
draft_network_reference() {
  step "draft: the network's reference line (scripts.geometry.network_reference: network.reference_line, one real mainline from the draft's own edges -> data/centerline.local.json, finished_centerline.json, dummies.json; every other edge named unjudged)"
  # a gate centreline left by the last run's kn5_to_gate_obj belongs to THAT kn5 (as draft_mesh: ledger 0060)
  rm -f "$PROJ/data/gate_centerline.json"
  (cd "$AIROSO" && python -m scripts.geometry.network_reference "$PROJ")
}
# <<< NETWORK REFERENCE LINE
draft_underlay() {
  step "draft: underlay -> loop.blend (scripts/blender/underlay.py: data/track.obj into GEN_* collections, never AUTH_*, never a scene reset)"
  [ -f "$AIROSO/scripts/blender/underlay.py" ] || { echo "no blend yet: scripts/blender/underlay.py (V3-PLAN P2 step 3) is not written"; exit 1; }
  "$BL" --background --python-exit-code 1 --python "$AIROSO/scripts/blender/underlay.py" -- "$PROJ" 2>&1 | grep "^\[underlay\]\|Error\|Traceback"
}

# --- draft: San Diego's assembler (tracks/<track>/scripts-v021 via V021_SHIM) + scripted authoring (airoso tools) ---
draft_deck_datum() {
  step "draft: real bridge decks between their real abutments (tools/deck_datum.py; LAWS L3, 3DEP cached)"
  # ledger 0046 v0.18.0 integration fix round: track.config.json road_datum.decks (y only, idempotent; no block = no-op)
  (cd "$AIROSO" && python tools/deck_datum.py "$PROJ")
}
draft_median_envelope() {
  step "draft: median envelope (self-gated)"
  (cd "$AIROSO" && python tools/median_envelope.py "$PROJ")
}
draft_terrain_sample() {
  step "draft: tiered terrain plan + 3DEP samples (cached; ledger 0046)"
  (cd "$AIROSO" && python -m scripts.elevation.terrain_sample "$PROJ")
}
draft_build_loop_blend() {
  step "draft: build loop.blend (scene regen — GEN layer)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python-expr "$V021_SHIM" --python "$V021/blender/build_loop_blend.py" -- "$PROJ" 2>&1 | grep "^\[blend\]\|Error\|Traceback" | tail -6)
}
# ledger 0080 2b (the SD freeway port): the same assembler, run by tools/fwlm_tiered_assembler_blend.py with its band
# clamp vectorised (byte-identical) and, with lm_intake.terrain_tiers, the far ground at the 3DEP's native spacing
# (tools/fwlm_terrain.py). A port's step only: Lake Murray's ship.json names build_loop_blend and never runs this one
draft_build_loop_blend_tiered() {
  step "draft: build loop.blend (scene regen — GEN layer; tiered terrain: tools/fwlm_tiered_assembler_blend.py; ledger 0080 2b)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python-expr "$V021_SHIM" --python "$AIROSO/tools/fwlm_tiered_assembler_blend.py" -- "$PROJ" 2>&1 | grep "^\[blend\]\|^\[fwlm-tiers\]\|Error\|Traceback" | awk '/^\[fwlm-tiers\]/ { t[nt++] = $0; next } { b[n++ % 9] = $0 } END { for (i = (n > 9 ? n - 9 : 0); i < n; i++) print b[i % 9]; for (i = 0; i < nt; i++) print t[i] }')
  # ^ the last 9 [blend] / error lines as before, then every [fwlm-tiers] line (2b round 2: under the old `tail -9` the
  #   nine [blend] lines after it dropped the tiers report from the PC's log)
}
draft_lm_intake() {
  step "draft: the track's line, widths and 3DEP into Lake Murray v4's assembler inputs (tools/lm_engine_intake.py; ledger 0078)"
  (cd "$AIROSO" && python tools/lm_engine_intake.py "$PROJ")
}
draft_route_connectors() {
  step "draft: side streets from Kevin's routes (airoso data/routes.json)"
  (cd "$AIROSO" && python tools/route_connectors.py "$PROJ")
}
draft_divide_connectors() {
  step "draft: divided side streets -> one trunk + island (Del Cerro)"
  (cd "$AIROSO" && python tools/divide_connectors.py "$PROJ")
}
draft_stubs() {
  # PHASE 5 (ledger 0054), opt-in: STUBS=<file> (default $SRC/stubs.json) — as tools/ship_sd.sh. Without a declaration
  # no stub file of an earlier run survives in the project and no stub step does anything.
  local decl="${STUBS:-$SRC/stubs.json}"
  if [ -f "$decl" ]; then
    cp "$decl" "$PROJ/data/stubs.json"
    [ -f "$SRC/data/stubs.3dep.json" ] && cp "$SRC/data/stubs.3dep.json" "$PROJ/data/stubs.3dep.json"
  else
    rm -f "$PROJ/data/stubs.json" "$PROJ/data/stubs.plan.json" "$PROJ/data/stubs.built.json" "$PROJ/data/verify_stubs.json"
  fi
  if [ -f "$PROJ/data/stubs.json" ]; then
    step "draft: phase-5 side-road stubs -> short connectors at their real width, heading and 3DEP grade (tools/stub_roads.py)"
    (cd "$AIROSO" && python tools/stub_roads.py apply "$PROJ")
  fi
}
draft_trim_connectors() {
  step "draft: trim connectors at the mainline edge"
  (cd "$AIROSO" && python tools/trim_connectors.py "$PROJ")
}
draft_expansion_decorate() {
  step "draft: the north pieces' authored paint + raised medians (tools/expansion_pieces.py decorate; none taken = no-op)"
  # ledger 0054 P3: as tools/ship_sd.sh (the paint each north piece carries, its raised medians -> median_bands.json)
  (cd "$AIROSO" && python tools/expansion_pieces.py decorate "$PROJ")
}
draft_pads_plan() {
  [ -f "$SRC/data/pads.3dep.json" ] && cp "$SRC/data/pads.3dep.json" "$PROJ/data/pads.3dep.json"
  step "draft: junction pads plan (tools/junction_pad.py: the J2-J4 pads on the roads as built, the stubs' far-edge 3DEP; none declared = no-op)"
  (cd "$AIROSO" && python tools/junction_pad.py plan "$PROJ")
}
draft_terrain_resample() {
  step "draft: tiered terrain re-planned on the trimmed connectors (only new vertices fetched)"
  (cd "$AIROSO" && python -m scripts.elevation.terrain_sample "$PROJ")
}
draft_rebuild_loop_blend() {
  step "draft: rebuild loop.blend with trimmed connectors"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python-expr "$V021_SHIM" --python "$V021/blender/build_loop_blend.py" -- "$PROJ" 2>&1 | grep "^\[blend\]\|Error\|Traceback" | tail -6)
}
draft_weld_mouths() {
  step "draft: weld every side-street mouth onto its host (mitre + warp: road, curb/sidewalk, markings; self-checked)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python-expr "$V021_SHIM" --python "$AIROSO/tools/weld_mouths_blend.py" -- "$PROJ" 2>&1 | grep "^\[weld\]\|Error\|Traceback" )
}
draft_seat_terrain() {
  step "author: seat the terrain under every road (verge finer than the road)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/seat_terrain_blend.py" -- "$PROJ" 2>&1 | grep "^\[seat\]\|Error\|Traceback" )
}
draft_densify_ribbon() {
  step "author: more columns where the mainline ribbon twists (tools/densify_ribbon_blend.py; ledger 0078; after the weld, no crease = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/densify_ribbon_blend.py" -- "$PROJ" 2>&1 | grep "^\[densify\]\|FATAL\|Error\|Traceback" )
}
# ledger 0080 (the SD freeway port): Lake Murray's own I-8 deck rails (scripts-v021 build_guardrails, unchanged) on the
# line's declared decks; a port's step only (Lake Murray's assembler lays its own rails and its ship.json never names it)
draft_deck_rails() {
  step "author: deck rails on the line's declared decks (tools/deck_rails_blend.py; Lake Murray's build_guardrails; ledger 0080)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/deck_rails_blend.py" -- "$PROJ" 2>&1 | grep "^\[deck-rails\]\|FATAL\|Error\|Traceback" )
}
draft_median_barrier() {
  step "author: the median barrier where the carriageways share one paved width (tools/median_barrier_blend.py; Caltrans Type 60; ledger 0080 2a)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/median_barrier_blend.py" -- "$PROJ" 2>&1 | grep "^\[median-barrier\]\|FATAL\|Error\|Traceback" )
}
draft_kerbs() {
  # ledger 0079 round K: a config with kerb.race_rule (Sand Creek) gets its runs BY RULE first (tools/race_kerbs.py: apex +
  # exit at each race corner, data/kerbs.race.json); no header otherwise (the circuits' traced runs are unchanged)
  if [ "$(pyq "import json,sys; print(bool((json.load(open(sys.argv[1],encoding='utf-8')).get('kerb') or {}).get('race_rule')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "author: race kerbs by rule at the race layout's corners (tools/race_kerbs.py; ledger 0079 round K; AUTHORED, not measured)"
    (cd "$AIROSO" && python tools/race_kerbs.py "$PROJ")
  fi
  step "author: racing kerbs from the traced runs on the ribbon's lane edge (tools/author_kerbs_blend.py; ledger 0078; no route.kerbs_file = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_kerbs_blend.py" -- "$PROJ" 2>&1 | grep "^\[kerbs\]\|FATAL\|Error\|Traceback" )
}
draft_seat_edges() {
  step "author: finer ground along the lane edges of the banked stretch (tools/seat_edges_blend.py; ledger 0078; no route.crossfall_file = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/seat_edges_blend.py" -- "$PROJ" 2>&1 | grep "^\[seat-edges\]\|Error\|Traceback" )
}
draft_strip_seam() {
  step "author: a ground seam along the edge strip's outer lip (tools/strip_seam_blend.py; ledger 0078; self-checked)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/strip_seam_blend.py" -- "$PROJ" 2>&1 | grep "^\[strip-seam\]\|Error\|Traceback" )
}
draft_far_ground() {
  step "author: the far ground from the lidar in place of the assembler's skirt (tools/far_ground_blend.py; ledger 0083 pass 4b; the grid untouched; self-checked; no terrain.far_ground = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/far_ground_blend.py" -- "$PROJ" 2>&1 | grep "^\[far-ground\]\|FATAL\|Error\|Traceback" )
}
draft_cutfill() {
  step "author: the ground graded to the road's built section, stacked legs held on their own side (tools/cutfill_blend.py; ledger 0078; terrain.cross_section.build false = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/cutfill_blend.py" -- "$PROJ" 2>&1 | grep "^\[cutfill\]\|FATAL\|Error\|Traceback" )
}
draft_lm_pads() {
  step "author: the lap's junction pads, the mainline arm (tools/lm_pads_blend.py: the lap cut at two rows, the measured deck, K-rails across the roads not taken; ledger 0078; self-checked; none declared = no-op)"
  (cd "$WS" && bl_filtered "^\[lm-pads\]\|FATAL\|Error\|Traceback" --background --python-exit-code 1 --python "$AIROSO/tools/lm_pads_blend.py" -- "$PROJ" )
}
draft_split_strip() {
  step "author: a long lap's edge strip cut along the line under AC's vertex cap (tools/split_strip_blend.py; ledger 0078; under the cap = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/split_strip_blend.py" -- "$PROJ" 2>&1 | grep "^\[split-strip\]\|Error\|Traceback" )
}
draft_aprons() {
  step "author: corner aprons (route.aprons: the return pavement, its curb + walk, the ground under it; self-checked; none declared = no-op)"
  # ledger 0054 P1 fix round: corner aprons (tools/author_aprons_blend.py; track.config.json route.aprons, absent = no-op)
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_aprons_blend.py" -- "$PROJ" 2>&1 | grep "^\[apron\]\|Error\|Traceback" )
}
draft_pads() {
  step "author: junction pads (tools/author_junction_pad_blend.py: one deck per crossroads welded onto its arms, curb returns, K-rail stubs, the ground seated; self-checked; none planned = no-op)"
  # ledger 0054 P3 step 2 (as tools/ship_sd.sh): 1ROAD_pad_<id> + 1KERB_sidewalk_pad<id> + 1WALL_STUB_PAD_<id>_<stub>
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_junction_pad_blend.py" -- "$PROJ" 2>&1 | grep "^\[pads\]\|Error\|Traceback" )
}
draft_triangulate_terrain() {
  step "author: triangulate the terrain (BEAUTY, what the retired decimation did to every face; no vertex moves)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/triangulate_terrain_blend.py" -- "$PROJ" 2>&1 | grep "^\[tri\]\|Error\|Traceback" )
}
draft_ground_release() {
  step "author: release the near-road ground to the real earth in the declared zones + a rail on every new drop (self-checked)"
  # ledger 0046 v0.18.0 integration fix round: track.config.json terrain.ground_release.zones -> data/ground_release.json
  # (3DEP, cached), applied to TERRAIN before the bridge bodies; a rail on the curb at every new drop. No zones = no-op
  (cd "$AIROSO" && python tools/ground_release.py "$PROJ")
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/ground_release_blend.py" -- "$PROJ" 2>&1 | grep "^\[release\]\|Error\|Traceback" )
}
draft_declared_medians() {
  # opt-in track.config.json route.declared_medians (Denver's Colfax bus-lane median, 2026-11-27): a raised median whose
  # centre line is DECLARED (a design drawing read into the track's source) and may stand off the line -> median_bands.json
  # island_w_by_vertex + island_off_by_vertex (tools/declared_medians.py, self-gated). Before `median`, which authors it
  step "draft: declared raised medians -> median_bands.json (tools/declared_medians.py: island centre off the line, self-gated)"
  (cd "$AIROSO" && python tools/declared_medians.py "$PROJ")
}
draft_median() {
  step "author: median island"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_median_blend.py" -- "$PROJ" 2>&1 | grep "^\[median" )
}
draft_stubs_author() {
  if [ -f "$PROJ/data/stubs.plan.json" ]; then
    step "author: phase-5 stubs — curb returns, corner pavement, K-rail barrier (tools/author_stubs_blend.py, self-checked)"
    (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_stubs_blend.py" -- "$PROJ" --stage author 2>&1 | grep "^\[stubs\]\|Error\|Traceback" )
  fi
}
draft_bespoke() {
  # ledger 0065 (Lake Murray v4 is the line, Kevin 2026-11-03: "don't lose those"): the buildings pipeline's planned blocks
  # (track.config.json scenery.bespoke.blocks -> source/bespoke/buildings.json) in place of the assembler's HOUSE / BUILDING
  # boxes, at the point tools/ship_sd.sh's SD_BESPOKE=1 rehearsal stood them (after the stubs, before the mouths are gapped),
  # so a full redraft stands v4's 7,600 blocks again; gate_houses counts them on the built road kn5. Exit 1 = loop.blend not saved
  step "author: the buildings pipeline's blocks in place of the assembler's boxes (tools/author_bespoke_blend.py: scenery.bespoke.blocks, self-checked)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_bespoke_blend.py" -- "$PROJ" 2>&1 | grep "^\[bespoke\]\|Error\|Traceback" )
}
draft_stubs_tidy() {
  if [ -f "$PROJ/data/stubs.plan.json" ]; then
    (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_stubs_blend.py" -- "$PROJ" --stage tidy 2>&1 | grep "^\[stubs\]\|Error\|Traceback" )
  fi
}
draft_mouth_returns() {
  # ledger 0086 (Kevin 2026-11-07 on Sand Creek's grid streets: "Doesn't connect, floats"; the fix: "Yes, build it"): Lake
  # Murray's stub returns on THROUGH mouths at each corner's measured radius, the corner paved, the ground pinned; after
  # lm_pads, before strip_seam / gap_mouths (both read data/mouth_returns.json). No route.mouth_returns = no-op
  step "author: corner returns at the through mouths (tools/mouth_returns_blend.py: measured radii, the corner paved, the ground pinned; ledger 0086; no route.mouth_returns = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/mouth_returns_blend.py" -- "$PROJ" 2>&1 | grep "^\[returns\]\|FATAL\|Error\|Traceback" )
}
draft_gap_mouths() {
  step "author: gap the mainline sidewalk at every mouth"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/gap_mouths_blend.py" -- "$PROJ" 2>&1 | grep "^\[gap" )
}
draft_islands() {
  step "author: measured concrete islands on a street's built road (tools/author_islands_blend.py; ledger 0079 round I; self-checked; no route.islands = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_islands_blend.py" -- "$PROJ" 2>&1 | grep "^\[islands\]\|FATAL\|Error\|Traceback" )
}
draft_paint() {
  step "author: measured road paint on a street's built road (tools/author_paint_blend.py; ledger 0079 round N; self-checked; no route.paint = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_paint_blend.py" -- "$PROJ" --stage draft 2>&1 | grep "^\[paint\]\|FATAL\|Error\|Traceback" )
}
draft_apron_road() {
  step "author: the mainline's measured apron (the edge strip's apron side) as its own 1ROAD object (tools/apron_road_blend.py; ledger 0085; self-checked; no route.edge_apron_file = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/apron_road_blend.py" -- "$PROJ" 2>&1 | grep "^\[apron-road\]\|FATAL\|Error\|Traceback" )
}
draft_ground_patch() {
  # ledger 0092 (Milford): a config that names terrain.lidar_patches_npz has its patches measured first, off that committed 1 m
  # lidar grid (tools/lidar_ground_patch.py --npz: no network; into terrain.lidar_patches_file, a build product); no key = no
  # header, nothing runs (Sand Creek and Pikes Peak commit their measured patches)
  local npz
  npz="$(pyq "import json,sys; print((json.load(open(sys.argv[1],encoding='utf-8')).get('terrain') or {}).get('lidar_patches_npz') or '')" "$PROJ/track.config.json" | tr -d '\r')"
  if [ -n "$npz" ]; then
    step "draft: the declared patches' lidar ground off the committed 1 m grid (tools/lidar_ground_patch.py --npz $npz; ledger 0092; no network)"
    local npy
    if ! npy="$(numpy_py)"; then
      echo "FATAL: tools/lidar_ground_patch.py needs numpy and \`python\` has none: set AIROSO_NUMPY_PY to a python that has it (a venv)" >&2
      exit 1
    fi
    (cd "$AIROSO" && "$npy" tools/lidar_ground_patch.py "$PROJ" --npz "$PROJ/$npz")
  fi
  step "author: TERRAIN seated on the measured lidar ground in the declared patches (tools/ground_patch_blend.py; ledger 0079 round I; self-checked; no terrain.lidar_patches = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/ground_patch_blend.py" -- "$PROJ" 2>&1 | grep "^\[ground-patch\]\|FATAL\|Error\|Traceback" )
}
draft_bridges() {
  step "author: bridge bodies under the overcrossings (soffit, fascia, abutments, pier bents; visual only, self-checked)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_bridges_blend.py" -- "$PROJ" 2>&1 | grep "^\[bridges\]\|Error\|Traceback" )
}
draft_scatter_strip() {
  step "author: export scatter positions, strip procedural vegetation (TreeFX replaces it)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/export_scatter_blend.py" -- "$PROJ" 2>&1 | grep "^\[scatter" )
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/strip_scenery_blend.py" -- "$PROJ" 2>&1 | grep "^\[strip" | cut -c1-160 )
}
draft_lamps_plan() {
  # ledger 0070 D1: an ENGINE-DRAFT track's lamp posts (no assembler writes them): the loop's walk + the clearance rules,
  # read on the draft's own built surfaces (data/track.obj) -> data/lights.local.json; opt-in, scenery.streetlights.planner
  # "engine_draft" (absent = nothing read or written). After mesh, before the underlay; `lamps` stands the model on it
  step "draft: lamp posts for the engine draft (tools/plan_streetlights.py: every 55 m alternating sides, off every road surface, >= 0.5 m from walls, no deck / pad -> data/lights.local.json; not opted in = no-op)"
  (cd "$AIROSO" && python tools/plan_streetlights.py "$PROJ")
}
draft_lamps() {
  step "author: Kevin's lamp model at every streetlight (LIGHTPOST + LIGHTS lens)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_lamps_blend.py" -- "$PROJ" 2>&1 | grep "^\[lamps\]\|Error\|Traceback" )
}
author_signs() {
  # ledger 0054 P4: after the race furniture, every ship (the furniture author empties the RACE_CLOSE_<TOKEN> collections
  # the race layouts' own plates live in); a track with no race layout gets its shared plates and nothing else
  step "author: W1-6 large-arrow signs at every tight corner (SIGNPLATE + SIGNARROW + SIGNPOST; the race layouts' own plates into RACE_CLOSE_<TOKEN>)"
  # ledger 0079 round K: a port whose slug names no tracks/<slug>/ (Sand Creek: sand_creek_raceway_lm in tracks/sand-creek-lm)
  # names its signs.json in track.config.json signs_file (synced in); absent = tools/place_signs.py's own lookup, as before
  local sg sga=()
  sg=$(pyq "import json,sys; print(json.load(open(sys.argv[1],encoding='utf-8')).get('signs_file') or '')" "$PROJ/track.config.json" | tr -d '\r')
  [ -n "$sg" ] && sga=(--signs "$PROJ/$sg")
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_signs_blend.py" -- "$PROJ" ${sga[@]+"${sga[@]}"} 2>&1 | grep "^\[signs\]\|Error\|Traceback" )
  (cd "$AIROSO" && python tools/verify_signs.py "$PROJ" --blend "$PROJ/loop.blend" --blender "$BL" ${sga[@]+"${sga[@]}"} | tail -8)
  (cd "$AIROSO" && PYTHONUTF8=1 python tools/plot_signs.py "$PROJ")
}
author_name_blades() {
  # ledger 0079 round K: MUTCD D3-1 street-name blades from the committed plan (tools/name_blades.py, OSM names), stood on
  # the built ground on the sign post (tools/author_name_blades_blend.py); no signs_name_blades.file = no-op. After signs.
  step "author: street-name blades at the lap's junctions (tools/author_name_blades_blend.py; ledger 0079 round K; no signs_name_blades = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_name_blades_blend.py" -- "$PROJ" 2>&1 | grep "^\[name-blades\]\|FATAL\|Error\|Traceback" )
}

# --- author: every ship (idempotent) ------------------------------------------------------------------------
author_race_bands() {
  [ -n "$RACE_IDS" ] || { no_race race_bands; return 0; }
  local lid
  # the planned and built containment verdicts of an earlier run are never read as this run's: removed first
  for lid in $RACE_IDS; do rm -f "$PROJ/data/no_route.$lid.planned.json" "$PROJ/data/no_route.$lid.json"; done
  step "author: race-corridor declaration v2 (tools/barrier_bands.py: corridor solve + self-gates + PLANNED no_route per race layout, hard)"
  (cd "$AIROSO" && python tools/barrier_bands.py "$PROJ")
}
author_race_planned_gate() {
  [ -n "$RACE_IDS" ] || { no_race race_planned_gate; return 0; }
  step "gate: PLANNED no_route per race layout (the declared walls contain the lane — read back, hard)"
  # a declaration that skipped or lost its planned fill cannot reach Blender.
  pyq "import json,os,sys
data=sys.argv[1]; bad=[]
for lid in sys.argv[2:]:
    p=os.path.join(data,'no_route.%s.planned.json'%lid)
    if not os.path.exists(p):
        bad.append(lid+': no planned verdict (data/no_route.%s.planned.json missing)'%lid); continue
    r=json.load(open(p,encoding='utf-8'))
    if not isinstance(r,dict):
        bad.append(lid+': the planned verdict is not a no_route report'); continue
    print('  %-9s planned: %s  leak_cells %s  blocked %s  forbidden_reached %s  spawns_unreached %s  reached %s m2'%(lid,
          'FAIL' if r.get('fail') else 'PASS', r.get('leak_cells'), len(r.get('blocked') or []),
          len(r.get('forbidden_reached') or []), len(r.get('spawns_unreached') or []), r.get('reached_m2')))
    if r.get('fail') is not False or (r.get('leak_cells') or 0)>0 or r.get('blocked') or r.get('forbidden_reached') or r.get('spawns_unreached'):
        bad.append(lid+': planned no_route FAIL')
if bad: raise SystemExit('PLANNED no_route: '+'; '.join(bad))" "$PROJ/data" $RACE_IDS
}
author_race_laps() {
  # ledger 0085 (Pikes Peak): a BARE race layout (kind race, no race_furniture) that names a lap gets its stitched line
  # here (scripts/geometry/race_lap.py -> data/lap.<id>.json); a furnished race layout's comes from barrier_bands. List it
  # before layout_dummies; a track that names no lap does not list it
  step "author: the race laps the layouts name (scripts/geometry/race_lap.py -> data/lap.<id>.json; ledger 0085)"
  (cd "$AIROSO" && python -m scripts.geometry.race_lap "$PROJ")
}
author_layout_dummies() {
  (cd "$AIROSO" && python tools/layout_dummies.py "$PROJ")         # data/dummies_<id>.json per layout; exit 1 on validation
}
author_race_author() {
  [ -n "$RACE_IDS" ] || { no_race race_author; return 0; }
  step "author: race furniture -> loop.blend: RACE (curb strips + kerbs, common) + RACE_CLOSE_<TOKEN> (one closure per race layout)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_race_furniture_blend.py" -- "$PROJ" 2>&1 | grep "^\[race\]\|Error\|Traceback" )
}
author_race_verify() {
  [ -n "$RACE_IDS" ] || { no_race race_verify; return 0; }
  step "author: verify the authored furniture against its declaration (tools/verify_race.py, hard: common set + each layout)"
  if [ "$HAS_MAIN" = 1 ]; then
  (cd "$AIROSO" && python tools/verify_race.py "$PROJ")            # data/race_verify.json; exit 1
  fi
  local lap
  for lap in $LAP_IDS; do                                          # ledger 0054: each lap's group on its own line
    (cd "$AIROSO" && python tools/verify_race.py "$PROJ" --lap "$lap")   # data/race_verify.<lap>.json; exit 1
  done
  (cd "$AIROSO" && python tools/plot_race_furniture.py "$PROJ" | tail -3)   # data/race_plots/*.png
}

author_college_split() {
  # ledger 0055 round 2 (Kevin: "realism+"; Lake Murray, opt-in route.college_split): College Avenue between rows v1130 and
  # v1476 as two roads. The track's own step (tracks/<track>/source/college_r2). The data first: college_split_data.py
  # --chain puts the mainline on the southbound road, makes the northbound road a connector, takes the island off those
  # rows, raises the east lamps and widens the released zone; what it computes from the project must BE the committed
  # college_split.data.json (the scene scripts read that file), and a project whose data already carries the split (seeded
  # from a College build) is verified and left as it is. Then three edits of loop.blend, each self-checked (exit 1 = not
  # saved) and a no-op on a scene that already carries it: the two ribbons, the middle (the old island out; the bank's
  # island and grass top, the east walk, the paint in), the ground and the east lamps. FIRST in the author phase:
  # walk_grade and the race steps author on the roads as they ship. Key absent = no-op, nothing read. Only a ship.json
  # that names it
  step "author: College Avenue as two roads (source/college_r2: the data held to the committed split, then the ribbons, the middle and the ground into loop.blend; ledger 0055 round 2; self-checked; not opted in = no-op)"
  local on s r2="$SRC/source/college_r2"
  on=$(pyq "import json,sys; print(1 if (json.load(open(sys.argv[1],encoding='utf-8')).get('route') or {}).get('college_split') else 0)" "$PROJ/track.config.json" | tr -d '\r')
  [ "$on" = 1 ] || { echo "  (route.college_split not declared: nothing to do)"; return 0; }
  (cd "$AIROSO" && python "$r2/college_split_data.py" "$PROJ" --chain)
  for s in split middle ground; do
    (cd "$WS" && "$BL" --background "$PROJ/loop.blend" --python-exit-code 1 --python "$r2/college_${s}_blend.py" 2>&1 | grep "^\[college_${s}\]\|FATAL\|Error\|Traceback" )
  done
}

author_median_rebuild() {
  # ledger 0099 round 3, item 1b (the Mac 2026-11-23; Lake Murray, opt-in route.median_rebuild): Mission Gorge Rd's long median
  # island was built unbroken across the real Margerum Avenue / Mission Vista Drive crossing. Its data is corrected at the
  # source (source/expansion/mg_median/fix_mg_median.py); the draft that builds islands never runs again on this chain, so
  # this step re-authors that ONE island in the scene: the old one is found exactly as the record's data built it (or the
  # step refuses), taken out, and the corrected data's islands are built by the island's own rule (tools/median_island.py,
  # the rule the draft tool builds with) and the assembler's own paint function. After college_split, before median_tops
  # (which gives the new decks their object). Key absent = no-op, the blend not opened. Only a ship.json that names it
  step "author: one median island re-authored from corrected data (tools/author_median_rebuild_blend.py: the old island found exactly or refused; ledger 0099 round 3; self-checked; not opted in = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_median_rebuild_blend.py" -- "$PROJ" --v021 "$V021" 2>&1 | grep "^\[median-rebuild\]\|FATAL\|Error\|Traceback" )
  # ledger 0099 round 3, item 4 (opt-in route.paint_rebuild): one connector's paint re-laid from corrected data (Lake Murray's
  # Jackson Dr north, a painted median: no island to rebuild); the old strips found exactly or refused. Key absent = no-op
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_median_rebuild_blend.py" -- "$PROJ" --paint-only --v021 "$V021" 2>&1 | grep "^\[median-rebuild\]\|FATAL\|Error\|Traceback" )
}

author_median_tops() {
  # ledger 0055, "Known defect" (the Mac 2026-11-23: option (a); Lake Murray, opt-in route.median_tops): every raised median
  # showed the road's asphalt between its curbs, because the median tool's grass top is part of TERRAIN and the prep (the
  # engine's, not changed) sets every 1GRASS vertex that has pavement under it to the deck less 0.02 m. The top of every
  # island is moved, face for face, out of TERRAIN into route.median_tops.object (1LAWN_...: in AC the name is the surface
  # and picks the material; track.config.json lawn_as_grass gives the LAWN key GRASS's own values). After college_split
  # (which rebuilds College's islands), before every step that reads the scene. Key absent = no-op, the blend not opened.
  # Only a ship.json that names it
  step "author: every median's grass top into its own object (tools/author_median_tops_blend.py: out of TERRAIN, which the prep pins under the road; ledger 0055; self-checked; not opted in = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_median_tops_blend.py" -- "$PROJ" 2>&1 | grep "^\[median-tops\]\|FATAL\|Error\|Traceback" )
}

author_lamp_heads() {
  # ledger 0099 (Kevin 2026-11-22: "Yes, light both heads"; opt-in scenery.streetlights.light_both_heads): every two-arm lamp's
  # back head gets its lens (LIGHTS_back, each LIGHTS_0 lens turned about its own pole), so ext_config clusters a second CSP
  # light per lamp and check_lights_ini wants both; key absent = no-op, the blend not saved. Only a ship.json that names it
  step "author: the back head of every two-arm lamp lit (tools/author_lamp_heads_blend.py: LIGHTS_back, one lens per back head; ledger 0099; self-checked; not opted in = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_lamp_heads_blend.py" -- "$PROJ" 2>&1 | grep "^\[heads\]\|FATAL\|Error\|Traceback" )
}

author_walk_grade() {
  # ledger 0099 round 1c (the street drops; opt-in route.walk_back_grade): the draft's walk falls 0.34 m over its 1.2 m back
  # grade, which drive_test's excursion sweep reads as a 0.142 m drop every 0.5 m (94 of Lake Murray's 96 street drops);
  # every back-grade lip is raised to the declared max_slope, nothing else moves. Key absent = no-op, the blend not saved.
  # Only a ship.json that names it
  step "author: the street walk's back grade no steeper than route.walk_back_grade (tools/author_walk_grade_blend.py: every lip raised, nothing else moves; ledger 0099; self-checked; not opted in = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_walk_grade_blend.py" -- "$PROJ" 2>&1 | grep "^\[walk-grade\]\|FATAL\|Error\|Traceback" )
}

author_draft_pads() {
  step "author: engine-draft junction pads -> AUTH_pads (tools/author_draft_pads_blend.py: the lap cut at each pad's two rows, one deck to the measured outline in source/pads/<id>.json, the ground under it; self-checked; none declared = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_draft_pads_blend.py" -- "$PROJ" 2>&1 | grep "^\[pads\]\|Error\|Traceback" )
}

author_bespoke() {
  step "author: the bespoke dressing the config declares -> AUTH_bespoke (tools/author_bespoke_blend.py: buildings, cones, scrub on the built ground; self-checked; none declared = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_bespoke_blend.py" -- "$PROJ" 2>&1 | grep "^\[bespoke\]\|Error\|Traceback" )
}
author_paint() {
  # ledger 0093: the measured paint that lies on the bespoke dressing's own surfaces (route.paint items with a "surface": High
  # Plains' pit-lane lines and gores on its PADAPRON pit lane and paddock), every ship, after author_bespoke rebuilt them;
  # the draft's paint (on ROAD) stays draft_paint's. No such item = no-op
  step "author: measured paint on the bespoke surfaces the config names (tools/author_paint_blend.py --stage author; ledger 0093; self-checked; no route.paint surface item = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_paint_blend.py" -- "$PROJ" --stage author 2>&1 | grep "^\[paint\]\|FATAL\|Error\|Traceback" )
}
author_paint_inventory() {
  # ledger 0096 (Denver Grand Prix PLAN 4b item 10; Kevin 2026-11-23: "Same with road paint, we do a terrible job currently"):
  # a track that names a paint inventory (track.config.json inventory.paint.file, the survey pilot's schema) is painted from it
  # and from nothing else, on the built road and every junction pad: every paint object the inventory did not author leaves
  # loop.blend, every item of a built grade is draped where it was read (AUTH_paint_inventory: MARKINGS_inv_* / YLINE_inv_*).
  # List it AFTER every step that lays road or paint (the weld, the pads, author_paint). The prep drops by-width paint again
  # before the export. No inventory.paint = no-op (every other track); the built paint is judged by gate_inventory
  step "author: road paint from the surveyed inventory, on the ribbon and the pads, nothing by width (tools/author_paint_inventory_blend.py; ledger 0096; self-checked; no inventory.paint = no-op)"
  (cd "$WS" && "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_paint_inventory_blend.py" -- "$PROJ" 2>&1 | grep "^\[paint-inventory\]\|FATAL\|Error\|Traceback" )
}

ship_grassfx_aerial() {
  step "ship: GrassFX zones off the track's aerial (tools/plan_grassfx_aerial.py; none declared = no-op), read by the track folder's ext_config"
  local gpy
  gpy="$(py_with numpy PIL)" || gpy=python     # only 0092's refined path imports numpy: without it, plain python as before
  "$gpy" "$AIROSO/tools/plan_grassfx_aerial.py" "$PROJ"
}

# --- prep: exactly these two, in this order ------------------------------------------------------------------
prep_prep() {
  step "ship: prep (AC naming, 65k splits; multi-layout: NO AC_* dummies in the road scene)"
  "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/build_kn5_loop.py" -- "$PROJ" 2>&1 | grep "prepped\|FATAL\|split 1GRASS\|split GRASS_FAR\|terrain tiles\|terrain conform\|gate line\|T-junctions\|kept-cell refinement\|house seat\|multi-layout\|Error\|Traceback" | cut -c1-200
  # ledger 0082 "Far ground (0.1.11)" (Milford): the far ground built as its own object left TERRAIN's skirt sunk in place so the
  # prep tiles the ground as before; take the sunk skirt out of the prepped tiles, first. Opt-in: terrain.far_ground.object;
  # none = no header, nothing runs (Lake Murray's chain is tools/ship_sd.sh, untouched)
  rm -f "$PROJ/data/far_ground.prep.json"
  if [ "$(pyq "import json,sys; print(bool(((json.load(open(sys.argv[1],encoding='utf-8')).get('terrain') or {}).get('far_ground') or {}).get('object')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: the far ground's sunk skirt out of the prepped ground tiles (tools/far_ground_prep_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/far_ground_prep_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[far-ground-prep\]\|FATAL\|Error\|Traceback"
  fi
  # ledger 0102 (Milford round 2; Kevin 2026-11-22 "Reshape the shoulder"): the ground between the prep's shelf and the
  # corridor patch's full weight graded outward on the lidar (no trench, no fall faster than fall_max) on the prepped scene,
  # before the pads, the re-seat and the road wear, which follow it. Opt-in: terrain.shoulder_grade; none = no header,
  # nothing runs (Lake Murray's chain is tools/ship_sd.sh, untouched); exit 1 = the blend not saved
  rm -f "$PROJ/data/shoulder_grade.json"
  if [ "$(pyq "import json,sys; print(bool((json.load(open(sys.argv[1],encoding='utf-8')).get('terrain') or {}).get('shoulder_grade')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: the road shoulder graded on the lidar ground (tools/shoulder_grade_blend.py; ledger 0102; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/shoulder_grade_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[shoulder\]\|FATAL\|Error\|Traceback"
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "shoulder_grade_blend failed"; exit 1; }
  fi
  # ledger 0046 v0.18.0 integration fix round: the I-8's own pavement on the PREPPED scene's final ground (scenery.freeway;
  # off = no data/freeway_i8.json = nothing runs). Part of prep: the split follows it (steps.prep stays prep, split)
  # a tiered terrain's prepped tiles carry far more vertices than their surface needs (ledger 0054 P3 repair round 3, as tools/ship_sd.sh):
  # thinned by error-bounded half-edge collapse, no vertex moves; no tier plan = no-op. Before the freeway drape, which reads this ground
  # ledger 0078 round 7: the stacked-leg hold again on the prepped ground (the draft step cutfill wrote its line; none = no
  # cutfill = nothing runs, no header: Lake Murray's chain is unchanged). Part of prep (steps.prep stays prep, split)
  if [ -f "$PROJ/data/cutfill.line.json" ]; then
    step "ship: the stacked-leg hold again on the prepped ground (tools/hold_stacked_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/hold_stacked_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[hold\]\|FATAL\|Error\|Traceback"
  fi
  # ledger 0078 round 8: a point-to-point stage's start, splits and finish (engine-july's prep places a lap's); only an
  # lm-v4 port whose config says loop false (the Rangely stage ports; never Lake Murray, never the freeway), no header
  # otherwise. Part of prep (steps.prep stays prep, split)
  if [ "$SPEC_ENGINE" = "lm-v4" ] && [ "$(pyq "import json,sys; print(json.load(open(sys.argv[1],encoding='utf-8')).get('loop', True) is False)" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: a point-to-point stage's start, splits and finish on the prepped scene (tools/stage_dummies_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/stage_dummies_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[stage-dummies\]\|FATAL\|Error\|Traceback"
  fi
  # ledger 0093: a circuit's DECLARED line, grid, pits and sectors in place of the prep's rule set (engine-july's: the grid on
  # the straightest 260 m, one AC_START, every facing node yawed from pts[0] -> pts[1]); only a config that declares
  # race_start (High Plains), no header otherwise: Lake Murray's chain is tools/ship_sd.sh, untouched. Part of prep
  # (steps.prep stays prep, split); before the road-wear bake, which reads only the road
  rm -f "$PROJ/data/circuit_dummies.json"
  if [ "$(pyq "import json,sys; print(bool(json.load(open(sys.argv[1],encoding='utf-8')).get('race_start')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: a circuit's declared line, grid, pits and sectors on the prepped scene (tools/circuit_dummies_blend.py; ledger 0093; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/circuit_dummies_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[circuit-dummies\]\|FATAL\|Error\|Traceback"
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "circuit_dummies_blend failed"; exit 1; }
  fi
  # ledger 0080 2a round 4: the median ground between two carriageways at different heights, as the lidar shows it, on the
  # PREPPED scene (the prep's pin would undo it); only a track whose config names lm_intake.median_barrier_file (the SD
  # freeway port), no header otherwise: Lake Murray's chain is unchanged. Part of prep (steps.prep stays prep, split)
  rm -f "$PROJ/data/median_ground.built.json"
  if [ -n "$(pyq "import json,sys; print((json.load(open(sys.argv[1],encoding='utf-8')).get('lm_intake') or {}).get('median_barrier_file') or '')" "$PROJ/track.config.json" | tr -d '\r')" ]; then
    step "ship: the median ground where the carriageways' heights differ (tools/median_ground_blend.py; ledger 0080 2a)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/median_ground_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[median-ground\]\|FATAL\|Error\|Traceback"
  fi
  rm -f "$PROJ/data/terrain_thin.json" "$PROJ/data/terrain_thin.nodes.json.gz"
  if [ -f "$PROJ/data/terrain.tiers.json.gz" ]; then
    step "ship: thin the terrain, every vertex where the chain put it (tools/thin_terrain_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/thin_terrain_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[thin\]\|Error\|Traceback"
  fi
  step "ship: the I-8's own pavement, lane lines and median barrier on the final ground (visual only; self-checked)"
  (cd "$AIROSO" && python tools/freeway_i8.py "$PROJ")
  if [ -f "$PROJ/data/freeway_i8.json" ]; then
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_freeway_blend.py" -- "$PROJ" --eng "$ENGINE" 2>&1 | grep "^\[freeway\]\|Error\|Traceback"
  fi
  # ledger 0054 P4 (buildings + rock), part of prep as the I-8 pavement is (steps.prep stays prep, split): the auto cuts'
  # steep faces -> 1GRASS_ROCK_<tile> on the prepped scene (no auto cut declared = no-op; exit 1 = the blend not saved).
  # ship_sd.sh thins the terrain before this (an echo there, not a step)
  step "ship: the road cuts' rock faces split out of the ground tiles (tools/rock_faces_blend.py: 1GRASS_ROCK_*, the sandstone skin, GRASS physics kept; self-checked; no auto cut declared = no-op)"
  rm -f "$PROJ/data/rock_faces.json"
  "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/rock_faces_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[rock\]\|Error\|Traceback"
  # ledger 0065: named repairs of the standing red gates on the prepped scene (tools/red_repairs.py names them off the last gate OBJ); no plan = no-op
  if [ -f "$PROJ/data/red_repairs.plan.json" ]; then
    step "ship: red repairs (tools/red_repairs_blend.py: the named kerb faces, the named ground slivers; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/red_repairs_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[red\]\|Error\|Traceback"
  fi
  # ledger 0099 round 1c (opt-in route.walk_back_grade, as the author step walk_grade): the ground is final only here, so a
  # raised walk lip standing over the prepped ground (a fill, where the prep's feather falls away 3 m out) is lowered onto
  # it, never past the draft's own back grade, never raised. After the red repairs (they match kerb vertices by place); no
  # key = no header, nothing runs. Part of prep (steps.prep stays prep, split); exit 1 = the blend not saved
  rm -f "$PROJ/data/walk_grade.seat.json"
  if [ "$(pyq "import json,sys; print(bool((json.load(open(sys.argv[1],encoding='utf-8')).get('route') or {}).get('walk_back_grade')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: the walk's raised lips seated on the prepped ground (tools/author_walk_grade_blend.py --seat: none over the ground, none past the draft's grade; ledger 0099; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/author_walk_grade_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" --seat 2>&1 | grep "^\[walk-grade\]\|FATAL\|Error\|Traceback"
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "author_walk_grade_blend --seat failed"; exit 1; }
  fi
  # ledger 0081 round 2: bespoke pads re-laid on the PREPPED ground's own triangles (Nevada's apron sat under the ground the
  # prep re-seated); only a config that sets scenery.bespoke.pads_seat "ground", no header otherwise (Lake Murray's chain is
  # unchanged). Part of prep (steps.prep stays prep, split); exit 1 = the blend not saved
  if [ "$(pyq "import json,sys; print(((json.load(open(sys.argv[1],encoding='utf-8')).get('scenery') or {}).get('bespoke') or {}).get('pads_seat') == 'ground')" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: the bespoke pads laid on the prepped ground's own triangles (tools/seat_pads_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/seat_pads_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[seat-pads\]\|FATAL\|Error\|Traceback"
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "seat_pads_blend failed"; exit 1; }
  fi
  # ledger 0082 pass 3 (Milford 0.1.8): the bespoke rails, tyre walls and screens moved with the ground the prep moved under them
  # (seated on the author ground, they stood buried in the prepped ground: Milford's G1 a median 0.39 m under it; High Plains'
  # pit-wall K-rail 0.29 m, ledger 0084 / 0089, its prefix added by scenery.bespoke.reseat_prefixes). Opt-in:
  # scenery.bespoke.reseat_on_prep true; no key = no header, nothing runs (Lake Murray's chain is tools/ship_sd.sh, untouched).
  # Before the road-wear bake (as Milford 0.1.9): the re-seat moves only the named furniture, the bake writes only road UVs.
  rm -f "$PROJ/data/reseat_bespoke.json"
  if [ "$(pyq "import json,sys; print(((json.load(open(sys.argv[1],encoding='utf-8')).get('scenery') or {}).get('bespoke') or {}).get('reseat_on_prep') is True)" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: the bespoke rails, tyre walls and screens re-seated on the prepped ground (tools/reseat_bespoke_blend.py; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/reseat_bespoke_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" 2>&1 | grep "^\[reseat\]\|FATAL\|Error\|Traceback"
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "reseat_bespoke_blend failed"; exit 1; }
  fi
  # ledger 0084 (opt-in: a track.config.json road_wear key; none = no header, nothing runs, the stale report removed): the
  # road's tone off the aerial and the rubber where tyres run, baked into a world atlas under the stock asphalt as detail;
  # UVs and materials only, every vertex where the chain put it. Last in prep: it reads the final 1ROAD (after the pads
  # above, which move only PADAPRON). Part of prep (steps.prep stays prep, split). road_wear.kerbs (opt-in, High Plains
  # 0.1.7): the race kerbs' own paint darkened where the line rides them, their u only
  rm -f "$PROJ/data/road_wear.json"
  if [ "$(pyq "import json,sys; print(bool(json.load(open(sys.argv[1],encoding='utf-8')).get('road_wear')))" "$PROJ/track.config.json" | tr -d '\r')" = "True" ]; then
    step "ship: road wear where tyres run + the road's tone off the aerial (tools/road_wear_blend.py; ledger 0084; self-checked)"
    "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/road_wear_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" --eng "$ENGINE" 2>&1 | grep "^\[road_wear\]\|FATAL\|Error\|Traceback"
  fi
}
prep_split() {
  local lid
  step "ship: split the prepped scene -> road / common race / closure per race layout / spawn scenes (tools/split_exports_blend.py)"
  "$BL" --background --python-exit-code 1 --python "$AIROSO/tools/split_exports_blend.py" -- "$PROJ/blender/$SLUG.blend" --project "$PROJ" --out-dir "$PROJ/blender/split" 2>&1 | grep "^\[split\]"
  for lid in $RACE_IDS; do
    [ -f "$PROJ/blender/split/loop_closure_$lid.blend" ] || { echo "split wrote no loop_closure_$lid.blend — race layout $lid would load no closure"; exit 1; }
  done
  local lap
  for lap in $LAP_IDS; do
    [ -f "$PROJ/blender/split/loop_race_$lap.blend" ] || { echo "split wrote no loop_race_$lap.blend — lap $lap would load no curb strip"; exit 1; }
  done
}

# --- ship ----------------------------------------------------------------------------------------------------
ship_export_road() {
  step "ship: export road kn5 (shared by all layouts, spawn-free)"
  "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/export_kn5_addon.py" -- "$PROJ" --blend "$PROJ/blender/split/loop_main.blend" 2>&1 | grep "KN5 EXISTS\|INI materials"
}
ship_export_race() {
  [ -n "$RACE_IDS" ] || { no_race export_race; return 0; }
  local lid tok lap
  rm -f "$PROJ/build/${SLUG}_race_"*.kn5      # a retired lap's common kn5 never rides along (ledger 0054)
  if [ "$HAS_MAIN" = 1 ]; then
  step "ship: export the COMMON race-furniture kn5 (curb strips + kerbs; loaded by every race layout)"
  "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/export_kn5_addon.py" -- "$PROJ" --blend "$PROJ/blender/split/loop_race.blend" --out "${SLUG}_race.kn5" 2>&1 | grep "KN5 EXISTS\|INI materials"
  # content guard: every mesh 1WALL_RACE* / 1KERB_RACE*, the race textures only, no AC_* node — exit 1 otherwise
  (cd "$AIROSO" && python -m scripts.modkit.inspect_kn5 "$PROJ/build/${SLUG}_race.kn5" --json "$PROJ/data/race_kn5.json" >/dev/null)
  (cd "$AIROSO" && python tools/check_race_kn5.py "$PROJ/data/race_kn5.json" --role common --bands "$PROJ/data/barrier_bands.json")
  fi
  for lap in $LAP_IDS; do
    # (an echo, not a `step`, as in tools/ship_sd.sh: tests/tools/test_ship_track_chain.py diffs the step headers)
    echo; echo "=================== ship: export lap $lap's COMMON race-furniture kn5 (its curb strips + kerbs; loaded by the race layouts on lap $lap)"
    "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/export_kn5_addon.py" -- "$PROJ" --blend "$PROJ/blender/split/loop_race_$lap.blend" --out "${SLUG}_race_$lap.kn5" 2>&1 | grep "KN5 EXISTS\|INI materials"
    (cd "$AIROSO" && python -m scripts.modkit.inspect_kn5 "$PROJ/build/${SLUG}_race_$lap.kn5" --json "$PROJ/data/race_$lap.kn5.json" >/dev/null)
    (cd "$AIROSO" && python tools/check_race_kn5.py "$PROJ/data/race_$lap.kn5.json" --role common --lap "$lap" --bands "$PROJ/data/barrier_bands.$lap.json")
  done
  for lid in $RACE_IDS; do
    # the owner token is the declaration's (barrier_bands.json corridors.<id>.token, from layouts[].closure_token;
    # a layout on a lap: its barrier_bands.<lap>.json — BB)
    tok=$(pyq "import json,sys; print(json.load(open(sys.argv[1],encoding='utf-8'))['corridors'][sys.argv[2]]['token'])" "$PROJ/data/${BB[$lid]}" "$lid")
    tok="${tok%$'\r'}"
    step "ship: export the $lid CLOSURE kn5 (1WALL_RACE_CLOSE_${tok^^}_* only; loaded by $lid alone)"
    "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/export_kn5_addon.py" -- "$PROJ" --blend "$PROJ/blender/split/loop_closure_$lid.blend" --out "${SLUG}_closure_$lid.kn5" 2>&1 | grep "KN5 EXISTS\|INI materials"
    (cd "$AIROSO" && python -m scripts.modkit.inspect_kn5 "$PROJ/build/${SLUG}_closure_$lid.kn5" --json "$PROJ/data/closure_$lid.kn5.json" >/dev/null)
    (cd "$AIROSO" && python tools/check_race_kn5.py "$PROJ/data/closure_$lid.kn5.json" --role closure --owner "$tok")
  done
}
ship_export_street() {
  # ledgers 0055, 0063, as tools/ship_sd.sh: what stands in the street layouts alone (the centre line, a chicane's island)
  rm -f "$PROJ/build/${SLUG}_street.kn5" "$PROJ/data/street_kn5.json"   # a retired street set never rides along
  [ -f "$PROJ/blender/split/loop_street.blend" ] || { echo; echo "(no street-only set: export_street skipped)"; return 0; }
  step "ship: export the STREET-ONLY kn5 (the centre line, a chicane's island; the non-race layouts alone)"
  "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/export_kn5_addon.py" -- "$PROJ" --blend "$PROJ/blender/split/loop_street.blend" --out "${SLUG}_street.kn5" 2>&1 | grep "KN5 EXISTS\|INI materials"
  (cd "$AIROSO" && python -m scripts.modkit.inspect_kn5 "$PROJ/build/${SLUG}_street.kn5" --json "$PROJ/data/street_kn5.json" >/dev/null)
  (cd "$AIROSO" && python tools/check_street_kn5.py "$PROJ/data/street_kn5.json")
}
ship_spawn_kn5() {
  step "ship: spawn kn5 per layout (nodes only: AC_START/PIT/HOTLAP/TIME from data/dummies_<id>.json)"
  "$BL" --background --python-exit-code 1 --python "$ENGINE/scripts/ac/build_spawn_kn5.py" -- "$PROJ" 2>&1 | grep "^\[spawn_kn5\]"
}
# ledger 0052: is this race layout named in track.config.json "ai".layouts (the writer's opt-in)?
ai_layout() {
  local r
  r=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(1 if sys.argv[2] in ((d.get('ai') or {}).get('layouts') or []) else 0)" "$PROJ/track.config.json" "$1")
  [ "${r%$'\r'}" = 1 ]
}
ship_ai() {
  local lid
  step "ship: AI lines per layout (race: V3 lane-offset drafts — GENERATED, ledger 0023; street: $STREET_AI)"
  for lid in $RACE_IDS; do
    # ledger 0052: a layout named in track.config.json "ai" is written on, and clamped to, the BUILT walls and road of
    # the kn5 set it loads (data/track.<id>.obj, extracted here: the writer refuses a missing or stale one) and is
    # judged at once against them. A track without the block writes the old draft, unjudged (as ship_sd.sh did).
    if ai_layout "$lid"; then
      (cd "$AIROSO" && python -m scripts.modkit.kn5_to_gate_obj "$PROJ" --kn5 "$PROJ/build/$SLUG.kn5" --kn5 "$PROJ/build/${RK[$lid]}" --kn5 "$PROJ/build/${SLUG}_closure_$lid.kn5" --out "$PROJ/data/track.$lid.obj")
    fi
    (cd "$AIROSO" && python -m scripts.ac.write_ai_line "$PROJ" --layout "$lid" | grep -v "^  v\|^frame")
    if ai_layout "$lid"; then
      step "gate: verify_ai_line --layout $lid (hard; ledger 0052 - the written line vs the BUILT walls and road)"
      (cd "$AIROSO" && python tools/verify_ai_line.py "$PROJ" --layout "$lid")
    fi
  done
  for lid in $STREET_IDS; do
    rm -rf "$PROJ/ai/$lid"; mkdir -p "$PROJ/ai/$lid"     # never leave a stale ai_draft.json beside a copied line
    if [ "$STREET_AI" = july ]; then
      cp "$JULY_AI/fast_lane.ai" "$JULY_AI/pit_lane.ai" "$JULY_AI/side_l.csv" "$JULY_AI/side_r.csv" "$PROJ/ai/$lid/"
      echo "ai/$lid/: STREET_AI=july — the July write_ai_line DRAFT copied from $JULY_AI/ (generated, not an"
      echo "  in-game recording; ledger 0047 Notes)"
    else
      (cd "$AIROSO" && python -m scripts.ac.write_ai_line "$PROJ" --layout "$lid" | grep -v "^  v\|^frame")
    fi
  done
}
ship_verify_kn5() {
  step "ship: verify_kn5 (hard — spawn-free road, common race kn5 + one closure kn5 per race layout (its token only), one spawn kn5 per layout, facing, side, lane, sectors)"
  (cd "$AIROSO" && python -m scripts.ac.verify_kn5 "$PROJ")
}
ship_road_obj() {
  # written BEFORE the track folder (ledger 0046): ext_config's GrassFX lists and make_treefx's SURFACE_MATERIALS read
  # the mesh names off it, and the 1GRASS tile count follows the terrain
  step "gate: road kn5 -> gate OBJ (engine frame) + gate centreline"
  # (+ the street-only kn5 when there is one, as tools/ship_sd.sh: data/track.obj is the STREET layout's kn5 set)
  local sk=""
  [ -f "$PROJ/build/${SLUG}_street.kn5" ] && sk="--kn5 $PROJ/build/${SLUG}_street.kn5"
  (cd "$AIROSO" && python -m scripts.modkit.kn5_to_gate_obj "$PROJ" --kn5 "$PROJ/build/$SLUG.kn5" $sk)
}
ship_track_folder() {
  step "ship: track folder (models_<id>.ini per layout, ui/<id>/, <id>/{map,data,ai}; a race layout without its closure kn5 is a HARD error)"
  (cd "$AIROSO" && python -m scripts.ac.track_folder "$PROJ") | grep -E "wrote|length_m|n_pits|layouts packed|removed stale|models|WARNING|ai/"
  cp "$PROJ/build/$SLUG.kn5" "$PROJ/build/$SLUG/"          # the race, closure + spawn kn5s are copied by track_folder itself
  # P4 lamps (ledger 0054 P4 step 2): one CSP [LIGHT_N] per lamp, at its lens, the approved look on every block — read
  # back off the WRITTEN ext_config.ini (0043 / 0056's duplicate-light class, hard); as in tools/ship_sd.sh
  (cd "$AIROSO" && python tools/check_lights_ini.py "$PROJ" --json "$PROJ/data/lights_ini_check.json")
}
ship_verify_inis() {
  step "ship: verify_kn5 --inis (hard — each race ini lists exactly road + common race + ITS closure + its spawns; none lists another layout's closure)"
  (cd "$AIROSO" && python -m scripts.ac.verify_kn5 "$PROJ" --inis)   # after the road-kn5 copy: every listed kn5 must be in the folder
}
ship_make_map() {
  step "ship: minimap in the KN5 frame, per layout (tools/make_map.py; a layout with map = lap gets its lap alone, map + outline)"
  (cd "$AIROSO" && python tools/make_map.py "$PROJ")
}
ship_treefx() {
  step "ship: TreeFX palms / street trees / scrub + the north network by zone (tools/make_treefx.py; the loop's cells byte-identical, the added cells per the aerial bins, caps by area)"
  # P4 trees (ledger 0054 P4 step 3 / A9): the loop's and the north's planted areas, densities and caps are printed here
  # before anything is written; data/treefx.report.json is the record (per zone, per species, the north per piece)
  (cd "$AIROSO" && python tools/make_treefx.py "$PROJ")
}
ship_race_scenery_gate() {
  [ -n "$RACE_IDS" ] || { no_race race_scenery_gate; return 0; }
  step "gate: scenery vs the race lanes and walls, on the WRITTEN trees.txt (tools/verify_race.py --scenery-only, hard)"
  if [ "$HAS_MAIN" = 1 ]; then
  (cd "$AIROSO" && python tools/verify_race.py "$PROJ" --scenery-only --trees "$PROJ/build/$SLUG/extension/trees/trees.txt")
  fi
  local lap
  for lap in $LAP_IDS; do                                          # ledger 0054: each lap's lanes and walls
    (cd "$AIROSO" && python tools/verify_race.py "$PROJ" --scenery-only --lap "$lap" --trees "$PROJ/build/$SLUG/extension/trees/trees.txt")
  done
}

# --- gate (exit codes collected; the verdict below decides the install) --------------------------------------
gate_verify_mouths() {
  step "gate: verify_mouths on the built road (every side-street mouth: mouth line, host lane, notch, approach — hard)"
  (cd "$AIROSO" && python tools/verify_mouths.py "$PROJ")
}
gate_verify_mouth_corners() {
  # ledger 0086: the corners beside every judged mouth (lip, the ground over the street's strip, the host's edge paint across
  # the opening) on the built road; opt-in route.verify_mouth_corners (not opted in = prints so, exit 0) — hard
  step "gate: verify_mouth_corners on the built road (corner lip <= 0.05 m, grass over the street strips <= 2.1 %, no edge line across an opening; R 9 turn drop reported — hard)"
  (cd "$AIROSO" && python tools/verify_mouth_corners.py "$PROJ")
}
gate_verify_stubs() {
  if [ -f "$PROJ/data/stubs.plan.json" ]; then
    step "gate: verify_stubs on the built road (every declared stub: present, welded, drivable to its barrier, the barrier curb to curb and seated — hard)"
    rm -f "$PROJ/data/verify_stubs.json"
    (cd "$AIROSO" && python tools/verify_stubs.py "$PROJ")
  fi
}
gate_verify_pads() {
  rm -f "$PROJ/data/verify_pads.json"
  if [ -f "$PROJ/data/pads.built.json" ]; then
    step "gate: verify_pads on the built road (every junction pad: present, single coverage, seams <= 10 mm, no grass / curb on the deck, barriers, node height vs 3DEP — hard)"
    (cd "$AIROSO" && python tools/verify_pads.py "$PROJ")
  fi
}
gate_textures() {
  # ledger 0079 (Kevin 2026-11-04: "Add textures"): every visible mesh of every kn5 the folder packs binds an EMBEDDED diffuse
  # (LAWS L7: a texture-less material renders black / AC's flat default); hard — exit 1 stops the chain
  step "gate: textures on everything (tools/verify_textures.py: every visible mesh of every packed kn5 binds an embedded diffuse — hard)"
  rm -f "$PROJ/data/verify_textures.json"
  (cd "$AIROSO" && python tools/verify_textures.py "$PROJ" --json "$PROJ/data/verify_textures.json")
}
gate_inventory() {
  # ledger 0096 (Denver Grand Prix PLAN 4b item 11; Kevin, E1: "Hard gates for Denver, opt-in elsewhere until proven"): the
  # built kn5 set each layout loads against the surveyed inventory, per class the config gates (inventory.<class>.gate true:
  # paint, lamps, signals, signs): present (every item built within its grade's tolerance, right type, facing the right way),
  # nothing extra, covered (every lap metre and junction has a record or a declared none); the share of each grade printed.
  # Hard: exit 1 stops the chain here and --force-install never covers it. No gated class = it says so and passes
  local lid KX
  step "gate: the built kn5 against the surveyed inventory, per layout (tools/inventory_gate.py: present, nothing extra, covered; ledger 0096; opt-in by inventory.<class>.gate, hard where on)"
  for lid in $LAYOUT_IDS; do
    rm -f "$PROJ/data/inventory_gate.$lid.json"
    if [[ " $RACE_IDS " == *" $lid "* ]]; then KX="--kn5 $PROJ/build/${RK[$lid]} --kn5 $PROJ/build/${SLUG}_closure_$lid.kn5"
    elif [[ " $BARE_RACE_IDS " == *" $lid "* ]]; then KX=""
    elif [ -f "$PROJ/build/${SLUG}_street.kn5" ]; then KX="--kn5 $PROJ/build/${SLUG}_street.kn5"; else KX=""; fi
    echo "  layout $lid:"
    (cd "$AIROSO" && python tools/inventory_gate.py "$PROJ" $KX --json "$PROJ/data/inventory_gate.$lid.json")
  done
}
gate_edge_report() {
  # ledger 0078: what stands beside the lane (the kerb or shoulder 1 m out, its rise, the ground 3 / 6 / 10 m out) on the
  # BUILT road. REPORT ONLY: no threshold exists, so it never sets a gate's exit code
  step "report: the road edge and the near-road ground on the built road (tools/edge_report.py; ledger 0078; not a gate)"
  (cd "$AIROSO" && python tools/edge_report.py "$PROJ") || echo "  (edge_report did not run; it gates nothing)"
}
gate_rib_check() {
  step "gate: terrain ribbing on the built ground (tools/rib_check.py: sub-cell features folded into staircases — hard)"
  (cd "$AIROSO" && python tools/rib_check.py "$PROJ" --json "$PROJ/data/rib_check.json")
}
gate_kn5_textures() {
  # ledger 0082 pass 2 (opt-in: only a ship.json that names it runs it): every texture the built kn5s' materials name is
  # embedded in them. The PC's first rehearsal of Milford 0.1.1 shipped a road kn5 five textures short (ENG without
  # airoso's assets/textures) and every other gate passed; only the byte count caught it. Hard: exit 1 stops the chain
  step "gate: every texture the built kn5s' materials name is embedded (tools/kn5_textures.py; ledger 0082 — hard)"
  rm -f "$PROJ/data/kn5_textures.json"
  (cd "$AIROSO" && python tools/kn5_textures.py "$PROJ/build" --json "$PROJ/data/kn5_textures.json")
}
gate_edge_smoothness() {
  # ledger 0087 (opt-in: only a ship.json that names it runs it): the built lane edge's 1 m second difference and its residual
  # to a robust fit, per side, on data/track.obj (Kevin 2026-11-07: "Milford should very smooth edges and they're ragged in
  # places"). Thresholds: tools/edge_smoothness.py GATE_DEFAULT (fleet/GATES-CHANGELOG.md). Hard: exit 1 stops the chain
  step "gate: the built lane edges are smooth (tools/edge_smoothness.py; ledger 0087 — hard)"
  rm -f "$PROJ/data/edge_smoothness.json"
  (cd "$AIROSO" && python tools/edge_smoothness.py "$PROJ" --gate-default --json "$PROJ/data/edge_smoothness.json")
}
gate_road_wear() {
  # ledger 0084 (opt-in: only a ship.json that names it runs it): on the BUILT road kn5, the road-wear surfaces' UVs are one
  # texel per texel_m of ground, round and never repeating; the shipped atlas follows the aerial; the rubber sits on the
  # declared line; the slots and textures are what the bake declared; with road_wear.kerbs, the race kerbs' levelled paint
  # and every kerb triangle's level against the line. Thresholds: tools/road_wear_check.py GATE (fleet/GATES-CHANGELOG.md).
  # Hard: exit 1 stops the chain
  step "gate: road wear on the built road kn5 (tools/road_wear_check.py; ledger 0084 — hard)"
  rm -f "$PROJ/data/road_wear_check.json"
  (cd "$AIROSO" && python tools/road_wear_check.py "$PROJ" --kn5 "$PROJ/build/$SLUG.kn5" --json "$PROJ/data/road_wear_check.json")
}
gate_house_seat() {
  step "gate: houses on the built ground (tools/house_seat_check.py: floating, sunken or buried buildings — hard)"
  (cd "$AIROSO" && python tools/house_seat_check.py "$PROJ" --json "$PROJ/data/house_seat_check.json")
}
gate_houses() {
  # ledger 0065 (Kevin 2026-11-03: "Lake Murray v4 had many more houses I[n] it this time, don't lose those"): the blocks
  # counted as connected shells on the BUILT road kn5 against the floors in track.config.json scenery.bespoke.house_gate
  # (v4's own counts); hard — exit 1 stops the chain, --force-install does not cover it
  step "gate: the houses on the built road kn5 (tools/house_gate.py: ROOFTOP / BUILDING + FARBLOCK / 1WALL_TILTUP shells against scenery.bespoke.house_gate — hard)"
  rm -f "$PROJ/data/house_gate.json"
  (cd "$AIROSO" && python tools/house_gate.py "$PROJ" --kn5 "$PROJ/build/$SLUG.kn5" --json "$PROJ/data/house_gate.json")
}
gate_buildings_source() {
  # 2026-12-02 (opt-in: only a ship.json that names it runs it; Denver Grand Prix first; Kevin: "quality over speed, realism
  # over creating things"): on the gate OBJ of the BUILT road kn5, every row of a scenery.bespoke.blocks group that says
  # "measured": true (tools/measured_massing.py). Since 2026-12-03 the rows are not their own authority: the gate derives
  # them from the group's pinned tables (roofprints, plan, cache with its holes, roof audit), joined on roofprint key and
  # building id, and the rows file must be exactly that set. Then per row: the built roof over its outline (IoU), its height
  # against the measured roof elevation, its own walls and its own collider round its outline, built ground under that
  # collider, no wall on a road or kerb, no roof no row accounts for, no held row built. Thresholds:
  # tools/building_gate.py (fleet/GATES-CHANGELOG.md 2026-12-02 and 2026-12-03). Hard: exit 1 stops the chain. No measured
  # group = it says so and passes
  step "gate: the measured buildings against their pinned tables (tools/building_gate.py: the rows, footprint, roof height, walls and collider, nothing on the road — hard)"
  rm -f "$PROJ/data/building_gate.json"
  (cd "$AIROSO" && python tools/building_gate.py "$PROJ" --json "$PROJ/data/building_gate.json")
}
gate_drive_test_street() {
  local lid rc
  step "gate: drive_test, street layout (hard)"
  for lid in $STREET_IDS; do
    rc=0; (cd "$AIROSO" && python -m scripts.geometry.drive_test "$PROJ" --layout "$lid" 2>&1 | grep -v "drive-time\] sweep" | tail -30) || rc=$?
    [ "$rc" = 0 ] || DT_S=$rc
  done
}
gate_drive_test_lines() {
  # ledger 0054 P3 step 7 (as tools/ship_sd.sh): the north network's own lines, both directions; a red here is never
  # installed (no reference to be "no worse than")
  rm -f "$PROJ/data/drive_test.expansion.json" "$PROJ/data/drive_test.line."*.json
  DT_L=0
  if [ -f "$PROJ/data/expansion.north.json" ] && grep -q '"authored_take"' "$PROJ/track.config.json"; then
    step "gate: drive_test --line expansion (the north network's own lines, both directions, on the street OBJ — hard, never covered by --force-install)"
    (cd "$AIROSO" && python tools/expansion_lines.py "$PROJ")
    (cd "$AIROSO" && python -m scripts.geometry.drive_test "$PROJ" --line expansion 2>&1 | grep -v "drive-time\] sweep" | tail -40) || DT_L=$?
  fi
}
gate_drive_test_network() {
  # ledger 0080 phase 2 (the SD freeway port only; Lake Murray's ship.json never names it): every network connector
  # (tools/network_connectors.py: I 8 westbound, ...) driven as a drive_test --line, on the same built OBJ — hard,
  # DT_L as the north network's lines (never covered by --force-install)
  rm -f "$PROJ/data/drive_test.network.json" "$PROJ/data/drive_test.line.network_"*.json
  step "gate: drive_test --line network (the freeway port's other carriageways, as swept — hard)"
  (cd "$AIROSO" && python tools/network_drive_lines.py "$PROJ") || DT_L=$?
  (cd "$AIROSO" && python -m scripts.geometry.drive_test "$PROJ" --line network 2>&1 | grep -v "drive-time\] sweep" | tail -40) || DT_L=$?
}
gate_audit_street() {
  if [ -n "$AUDIT_NOTE" ]; then step "gate: audit_mesh, street (hard total; $AUDIT_NOTE)"; else step "gate: audit_mesh, street (hard total)"; fi
  AU_S=0; (cd "$AIROSO" && python -m scripts.geometry.audit_mesh "$PROJ" 2>&1 | tail -16) || AU_S=$?
}
gate_stage_force() {
  # ledger 0078 round 12: Kevin's force for a stage port, by place and row (tools/stage_force.py; the port's
  # gates.drive1.force_exemptions.stage). Records only (exit 0); its verdict decides whether --force-install may pass
  # the red drive_test. List it LAST in steps.gate.
  step "gate: Kevin's force for a stage, by place and row (tools/stage_force.py; --force-install only where every red row is a forced one)"
  (cd "$AIROSO" && python tools/stage_force.py "$PROJ")
  D1_FORCE_OK=$(pyq "import json,os,sys
p=sys.argv[1]
print(1 if os.path.exists(p) and json.load(open(p,encoding='utf-8')).get('force_install_ok') is True else 0)" "$PROJ/data/stage_force.json")
  D1_FORCE_OK="${D1_FORCE_OK%$'\r'}"
  SF_RAN=1
}
gate_race_gates() {
  [ -n "$RACE_IDS" ] || { no_race race_gates; return 0; }
  local lid rc
  for lid in $RACE_IDS; do
    step "gate: $lid — road + common race + ITS closure kn5 -> ONE gate OBJ (the kn5 set $lid loads) — data/track.$lid.obj"
    (cd "$AIROSO" && python -m scripts.modkit.kn5_to_gate_obj "$PROJ" --kn5 "$PROJ/build/$SLUG.kn5" --kn5 "$PROJ/build/${RK[$lid]}" --kn5 "$PROJ/build/${SLUG}_closure_$lid.kn5" --out "$PROJ/data/track.$lid.obj")
    step "gate: drive_test --layout $lid (hard; the declared corridor lane — barrier_missing and obstruction_stations must be 0)"
    rc=0; (cd "$AIROSO" && python -m scripts.geometry.drive_test "$PROJ" --layout "$lid" 2>&1 | grep -v "drive-time\] sweep" | tail -40) || rc=$?
    [ "$rc" = 0 ] || DT_R=$rc
    step "gate: audit_mesh --layout $lid (D exempt on THIS layout's bands only; W: no race strip through another wall)"
    rc=0; (cd "$AIROSO" && python -m scripts.geometry.audit_mesh "$PROJ" --layout "$lid" 2>&1 | tail -18) || rc=$?
    [ "$rc" = 0 ] || AU_R=$rc
    step "gate: no_route --layout $lid, BUILT (hard; flood fill from AC_START_0 on data/track.$lid.obj — 0 leaks, lap complete, every spawn reached)"
    rc=0; (cd "$AIROSO" && python tools/no_route.py "$PROJ" --layout "$lid" 2>&1 | tail -30) || rc=$?
    [ "$rc" = 0 ] || NR_R=$rc
  done
}
gate_fold_fans() {
  # ledger 0050: every levelled mainline fold pinch, read on every layout's BUILT gate OBJ (after race_gates wrote them);
  # hard — exit 1 stops the chain, --force-install does not cover it
  step "gate: verify_fold_fans (every levelled mainline fold pinch, all layouts, on the BUILT gate OBJs — hard)"
  rm -f "$PROJ/data/verify_fold_fans.json"
  (cd "$AIROSO" && python tools/verify_fold_fans.py "$PROJ")
}
gate_kn5_ground() {
  # ledger 0054 P3 repair round 1 (the gates lens: EXPANSION-PLAN V5 lists kn5_ground_check on all three layouts and
  # neither chain ran it): scripts/ac/kn5_ground_check.py on the kn5 SET each layout loads (the road + the street-only kn5,
  # or + the common race kn5 + its closure) — double-sheet terrain, furniture seating, lamp masts, the road on the ground
  # (kn5-internal: data/track.obj is this kn5's own gate OBJ); data/kn5_ground_check.<id>.json. A red counts with the
  # street gates (KG): --force-install covers it only where no key is worse than the reference (ledger 0047)
  local lid rc KX
  step "gate: kn5_ground_check per layout (EXPANSION-PLAN V5: the kn5 set each layout loads — terrain sheets, furniture seating, lamp masts, the road on the ground)"
  KG=0
  for lid in $LAYOUT_IDS; do
    rm -f "$PROJ/data/kn5_ground_check.$lid.json"
    if [[ " $RACE_IDS " == *" $lid "* ]]; then KX="--kn5 $PROJ/build/${RK[$lid]} --kn5 $PROJ/build/${SLUG}_closure_$lid.kn5"
    elif [[ " $BARE_RACE_IDS " == *" $lid "* ]]; then KX=""   # a race with no furniture loads the road and its spawns alone
    elif [ -f "$PROJ/build/${SLUG}_street.kn5" ]; then KX="--kn5 $PROJ/build/${SLUG}_street.kn5"; else KX=""; fi
    rc=0; (cd "$AIROSO" && python -m scripts.ac.kn5_ground_check "$PROJ" $KX --json "$PROJ/data/kn5_ground_check.$lid.json" 2>&1 | tail -14) || rc=$?
    echo "  kn5_ground_check $lid: exit $rc"
    [ "$rc" = 0 ] || KG=$rc
  done
}

# =============================================================================================================
# --- draft: the Lariat's data stages (V3-PLAN P2 steps 1, 4, 5; ledger 0048). One block, appended: the steps
# above are untouched. Tools run from airoso on "$PROJ"; none needs Blender (is_data_step lists them).
# =============================================================================================================
draft_road_profile() {
  step "draft: road profile by station + declared decks held straight (scripts.elevation.road_profile --write: capture.bridges)"
  (cd "$AIROSO" && python -m scripts.elevation.road_profile "$PROJ" --write)
}
draft_measured_widths() {
  step "draft: measured widths over the OSM table, local frame (scripts.gps.measured_widths: aerial > published > OSM)"
  (cd "$AIROSO" && python -m scripts.gps.measured_widths "$PROJ")
}
draft_crossfall() {
  step "draft: crossfall inside the real-width footprint, construction-standard fill (scripts.elevation.crossfall, estimated)"
  (cd "$AIROSO" && python -m scripts.elevation.crossfall "$PROJ")
}
draft_verify_crossfall() {
  step "gate: crossfall roll rate (tools/verify_crossfall.py: <= 4 % per 30 m, no +-3 % swing within 30 m — hard)"
  (cd "$AIROSO" && python tools/verify_crossfall.py "$PROJ")
}

# =============================================================================================================
# LARIAT DRIVE-1 GATES (V3-PLAN P5, ledger 0048; 2026-10-12). One block, kept apart from the vocabulary above:
# the new road-and-ground gates that judge the BUILT road (data/track.obj, written by gate_road_obj from the
# shipped kn5 — list them after road_obj). Their exits collect in D1_G, which the verdict reads beside the street
# drive_test / audit exits: red stops the install, and --force-install covers it exactly as it covers those (the
# caller asserts no metric is worse than the reference). The stale verdict file is removed first, so a gate that
# dies reads as red, never as last run's pass.
# =============================================================================================================
D1_G=0
D1_RI=-; D1_SL=-; D1_V=-   # each Drive-1 gate's own exit for the summary line ('-' = not run); D1_G = any of them red
D1_FORCE_OK=1   # the Drive-1 verdict's July comparison (tools/drive1_gates.py force_install_ok); 1 where no verdict step runs
gate_road_inventory() {
  local rc
  step "gate: road inventory on the built road (tools/verify_road_inventory.py: no HIGHWAY*/HWYSTRUCT*/MOUNTAINS*, every pavement triangle on the route or in a declared exemption, the pavement is the lap — hard)"
  rm -f "$PROJ/data/road_inventory.json"
  rc=0; (cd "$AIROSO" && python tools/verify_road_inventory.py "$PROJ" 2>&1 | tail -24) || rc=$?
  D1_RI=$rc
  [ "$rc" = 0 ] || D1_G=$rc
}
gate_stacked_legs() {
  local rc
  step "gate: stacked legs on the built road (tools/verify_stacked_legs.py, L4: nothing between stacked legs seated to the other leg — hard)"
  rm -f "$PROJ/data/stacked_legs.json"
  rc=0; (cd "$AIROSO" && python tools/verify_stacked_legs.py "$PROJ" 2>&1 | tail -16) || rc=$?
  D1_SL=$rc
  [ "$rc" = 0 ] || D1_G=$rc
}
gate_drive1_verdict() {
  # the Drive-1 verdict (V3-PLAN P5's Drive-1 set read off every report of THIS build; tools/drive1_gates.py, from
  # branch 793441f 2026-10-12, on main's report names 2026-11-01): red stops the install with the road gates above, and
  # its July comparison decides whether --force-install may pass a red build at all. List it LAST in steps.gate.
  local rc
  step "gate: the Drive-1 verdict (tools/drive1_gates.py: P5's Drive-1 set, gating vs recorded rows; the July reference for --force-install)"
  rm -f "$PROJ/data/drive1_gates.json"
  rc=0; (cd "$AIROSO" && python tools/drive1_gates.py "$PROJ") || rc=$?
  D1_V=$rc
  [ "$rc" = 0 ] || D1_G=$rc
  D1_FORCE_OK=$(pyq "import json,os,sys
p=sys.argv[1]
print(1 if os.path.exists(p) and json.load(open(p,encoding='utf-8')).get('force_install_ok') is True else 0)" "$PROJ/data/drive1_gates.json")
  D1_FORCE_OK="${D1_FORCE_OK%$'\r'}"
}

# a draft step that needs no Blender (what --draft-only runs)
is_data_step() {
  case "$1" in
    gps|aerial|paint_centreline|remap_config|verify_centreline_paint|route_oneway_check|elev|project|profile|widths|grid|mesh) return 0;;
    lamps_plan) return 0;;
    road_profile|measured_widths|crossfall|verify_crossfall) return 0;;
    net|classify|network_elev|network_mesh|network_reference) return 0;;
    deck_datum|median_envelope|route_connectors|divide_connectors|trim_connectors|terrain_sample|terrain_resample) return 0;;
    lm_intake) return 0;;
    *) return 1;;
  esac
}

# =============================================================================================================
# ship.json -> variables (tools/ship_track_spec.py validates; nothing read here is ever executed)
# =============================================================================================================
SPEC_LINES=$(cd "$AIROSO" && python tools/ship_track_spec.py "$SPEC" "$TRACK") || { echo "ship.json refused (above): $SPEC"; exit 2; }
WS=""; WS_SUB=""; REQUIRE_RACE=0; UI_PREFIX=""; AUDIT_NOTE=""; JULY_AI=""; SPEC_ENGINE="airoso"
DRAFT=(); AUTHOR=(); PREP=(); SHIP=(); GATE=()
IN_REQ=(); IN_OPT=(); IN_GLOB=(); IN_DIR=(); IN_ASSET=(); IN_SEED=()
OUT_REQ=(); OUT_FILE=(); OUT_DIR=(); OUT_RM=(); OUT_MAP_FROM=(); OUT_MAP_TO=()
while IFS=$'\t' read -r k v w; do
  v="${v%$'\r'}"; w="${w%$'\r'}"
  case "$k" in
    workshop) WS="$v";;
    workshop_project) WS_SUB="$v";;
    require_race_layout) REQUIRE_RACE="$v";;
    ui_name_prefix) UI_PREFIX="$v";;
    audit_note) AUDIT_NOTE="$v";;
    street_ai_july) JULY_AI="$v";;
    engine) SPEC_ENGINE="$v";;
    step.draft) DRAFT+=("$v");;
    step.author) AUTHOR+=("$v");;
    step.prep) PREP+=("$v");;
    step.ship) SHIP+=("$v");;
    step.gate) GATE+=("$v");;
    in.required) IN_REQ+=("$v");;
    in.optional) IN_OPT+=("$v");;
    in.globs) IN_GLOB+=("$v");;
    in.dirs) IN_DIR+=("$v");;
    in.assets) IN_ASSET+=("$v");;
    in.seed) IN_SEED+=("$v");;
    out.required) OUT_REQ+=("$v");;
    out.files) OUT_FILE+=("$v");;
    out.dirs) OUT_DIR+=("$v");;
    out.remove) OUT_RM+=("$v");;
    out.map) OUT_MAP_FROM+=("$v"); OUT_MAP_TO+=("$w");;
    "") ;;
    *) echo "tools/ship_track_spec.py wrote an unknown key '$k'"; exit 2;;
  esac
done <<< "$SPEC_LINES"
# the closed vocabulary: every name is a function above, or the chain stops here (exit 2, nothing touched)
for n in ${DRAFT[@]+"${DRAFT[@]}"}; do declare -F "draft_$n" >/dev/null || { echo "ship.json steps.draft: unknown step '$n' (no draft_$n in tools/ship_track.sh)"; exit 2; }; done
for n in ${AUTHOR[@]+"${AUTHOR[@]}"}; do declare -F "author_$n" >/dev/null || { echo "ship.json steps.author: unknown step '$n' (no author_$n in tools/ship_track.sh)"; exit 2; }; done
for n in ${PREP[@]+"${PREP[@]}"}; do declare -F "prep_$n" >/dev/null || { echo "ship.json steps.prep: unknown step '$n' (no prep_$n in tools/ship_track.sh)"; exit 2; }; done
for n in ${SHIP[@]+"${SHIP[@]}"}; do declare -F "ship_$n" >/dev/null || { echo "ship.json steps.ship: unknown step '$n' (no ship_$n in tools/ship_track.sh)"; exit 2; }; done
for n in ${GATE[@]+"${GATE[@]}"}; do declare -F "gate_$n" >/dev/null || { echo "ship.json steps.gate: unknown step '$n' (no gate_$n in tools/ship_track.sh)"; exit 2; }; done
# the engine (ledger 0078): engine-july for San Diego (always) and for a track whose ship.json says "engine": "lm-v4"
if [ "$TRACK" = "san-diego-lake-murray" ] || [ "$SPEC_ENGINE" = "lm-v4" ]; then
  ENGINE="${ENG:-C:/Users/Owner/Documents/GitHub/engine-july}"
else
  ENGINE="$AIROSO"
fi
if [ "$STREET_AI" = july ] && [ -z "$JULY_AI" ]; then echo "STREET_AI=july: ship.json names no street_ai_july for $TRACK"; exit 2; fi
# --from names a step of THIS ship.json's draft / author / prep / ship phases; never a gate (the gates always run)
if [ -n "$FROM" ]; then
  case " ${DRAFT[*]:-} ${AUTHOR[*]:-} ${PREP[*]:-} ${SHIP[*]:-} " in
    *" $FROM "*) ;;
    *) echo "--from '$FROM' is not a draft / author / prep / ship step of $SPEC (the gates always run); resume at one of: ${DRAFT[*]:-} ${AUTHOR[*]:-} ${PREP[*]:-} ${SHIP[*]:-}"; exit 2;;
  esac
fi

# =============================================================================================================
# SHIP_VARIANT: one of the track's drive1_variants, and a run that drafts in full (exit 2, nothing touched)
if [ -n "$VARIANT" ]; then
  case "$VARIANT" in *[!a-z0-9_]*) echo "SHIP_VARIANT '$VARIANT' is not a variant id"; exit 2;; esac
  pyq "import json,sys
t=json.load(open(sys.argv[1],encoding='utf-8')).get('drive1_variants') or {}
known=sorted(k for k in t if not k.startswith('_'))
if sys.argv[2] not in known: sys.exit('SHIP_VARIANT %r is not in track.config.json drive1_variants (known: %s)'%(sys.argv[2],known))" "$SRC/track.config.json" "$VARIANT" || exit 2
  if [ "$SKIP_BLEND" = 1 ] || [ -n "$FROM" ]; then
    echo "SHIP_VARIANT=$VARIANT drafts the blend for its own edge: --skip-blend and --from would prep a loop.blend drafted for another (D4)"; exit 2
  fi
fi
# the rails: absolute paths, nothing inside airoso, scratch derived from the workshop path — all before any copy
# =============================================================================================================
WS_PROJ="$WS/$WS_SUB"        # the real workshop's project folder (ship.json workshop + workshop_project)
PROJ="${SHIP_PROJ:-$WS_PROJ}"
case "$PROJ" in
  /*|[A-Za-z]:/*|[A-Za-z]:\\*) ;;
  *) echo "SHIP_PROJ must be an absolute path, got '$PROJ'"; exit 2;;
esac
# compare paths the way Windows does: one spelling (cygpath -m: C:/...), forward slashes, any case
norm() { local p; p=$(cygpath -m "$1" 2>/dev/null || printf '%s' "$1"); p="${p//\\//}"; p="${p%/}"; printf '%s' "$p" | tr '[:upper:]' '[:lower:]'; }   # tr, not ${p,,}: macOS /bin/bash is 3.2
for root in "$AIROSO" "$AIROSO_MAIN"; do
  case "$(norm "$PROJ")" in
    "$(norm "$root")"|"$(norm "$root")"/*) echo "SHIP_PROJ '$PROJ' is inside airoso — use a scratch copy outside the repo"; exit 2;;
  esac
  case "$(norm "$WS")" in
    "$(norm "$root")"|"$(norm "$root")"/*) echo "ship.json workshop '$WS' is inside airoso — a workshop lives outside the repo"; exit 2;;
  esac
done
if [ "$REHEARSAL" = 0 ] && [ "$(norm "$PROJ")" = "$(norm "$WS_PROJ")" ]; then SCRATCH=0; else SCRATCH=1; fi
# the assembler's build_loop_blend.py / the weld do `from scripts.geometry import ...`: V021_SHIM (--python-expr runs
# before --python) registers `scripts` as the track's scripts-v021 package FIRST, so every `scripts.*` import inside
# them resolves there — never to airoso's engine, never to a scripts/ beside the project (as tools/ship_sd.sh)
V021="$SRC/scripts-v021"
if [ ! -f "$V021/blender/build_loop_blend.py" ] && [ "$SPEC_ENGINE" = "lm-v4" ]; then
  V021="$AIROSO/tracks/san-diego-lake-murray/scripts-v021"     # Lake Murray v4's assembler, never a per-track copy (ledger 0078)
fi
V021_SHIM="import sys, importlib.util as u; s=u.spec_from_file_location('scripts', r'$V021/__init__.py', submodule_search_locations=[r'$V021']); m=u.module_from_spec(s); sys.modules['scripts']=m; s.loader.exec_module(m)"
for n in ${DRAFT[@]+"${DRAFT[@]}"}; do case "$n" in build_loop_blend|build_loop_blend_tiered|rebuild_loop_blend|weld_mouths)
  [ -f "$V021/blender/build_loop_blend.py" ] || { echo "ship.json steps.draft names $n but there is no assembler at $V021/blender/build_loop_blend.py"; exit 2; };;
esac; done
echo "track: $TRACK   workshop project: $PROJ$( [ "$SCRATCH" = 1 ] && printf ' (scratch: no sync-back, no install)')"
echo "engine (prep / export / spawn): $ENGINE"

# no blend and nothing in this run that can build one: stop before anything runs (V3-PLAN P1 done-when)
blend_builder_ready() {
  local n
  [ "$SKIP_BLEND" = 0 ] || return 1
  # resuming past the draft: nothing in this run builds the blend
  if [ -n "$FROM" ]; then case " ${DRAFT[*]:-} " in *" $FROM "*) ;; *) return 1;; esac; fi
  for n in ${DRAFT[@]+"${DRAFT[@]}"}; do case "$n" in
    build_loop_blend|build_loop_blend_tiered) [ -f "$V021/blender/build_loop_blend.py" ] && return 0;;
    underlay) [ -f "$AIROSO/scripts/blender/underlay.py" ] && return 0;;
  esac; done
  return 1
}
# ledger 0099 (opt-in, ship.json sync_in.seed): a seeded loop.blend is a blend — the sync-in below copies airoso's
# committed one into a project that has none (Lake Murray: the hand-authored blend no draft may regenerate)
seed_blend_ready() {
  local f
  for f in ${IN_SEED[@]+"${IN_SEED[@]}"}; do
    [ "$f" = "loop.blend" ] && [ -f "$SRC/loop.blend" ] && return 0
  done
  return 1
}
if [ "$DRAFT_ONLY" = 0 ] && [ ! -f "$PROJ/loop.blend" ] && ! seed_blend_ready && ! blend_builder_ready; then
  echo; echo "no blend yet: $PROJ/loop.blend does not exist and nothing in this run can build it"
  if [ "$SKIP_BLEND" = 1 ]; then echo "  (--skip-blend resumes from an authored loop.blend)"
  elif [ -n "$FROM" ]; then echo "  (--from $FROM resumes past the draft; the draft that builds the blend ran in no earlier run)"
  else echo "  (draft steps: ${DRAFT[*]:-none}; the blend builder is build_loop_blend (tracks/$TRACK/scripts-v021) or underlay (scripts/blender/underlay.py, V3-PLAN P2 step 3) — list one in steps.draft)"; fi
  echo "  --draft-only runs the draft's data steps. Nothing synced in, nothing run, nothing installed."
  if [ "$DRY" = 1 ]; then echo "DRY RUN: stopped cleanly at 'no blend yet'."; exit 0; fi
  exit 1
fi

# THE FRAME (ledger 0060, 2026-10-29). This chain's frame is San Diego's: the prep imports the draft's local (E, up, N)
# as Blender (E, N, up), the exporter writes kn5 (E, up, -N) — geographically right with NO mirror and NO yaw (Lake
# Murray 0.19.1: mirror_x false, true_north_rotation_deg 0). mirror_x + true_north 180 were the V1 OBJ program's own
# import convention (x, -z, y) and its sun fix; through THIS chain they ship a MIRRORED track (every turn the wrong way)
# with the sun 180 deg off, every gate self-consistent and blind to it. Refused on the source config before any copy.
FRAME=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print('%s %s'%(bool(d.get('mirror_x',False)), float(d.get('true_north_rotation_deg') or 0.0)))" "$SRC/track.config.json")
FRAME="${FRAME%$'\r'}"
if [ "$FRAME" != "False 0.0" ]; then
  echo "track.config.json (mirror_x, true_north_rotation_deg) = ($FRAME): the chain's frame is San Diego's — mirror_x false, true_north_rotation_deg 0 (ledger 0060, 2026-10-29). mirror_x + 180 were the V1 OBJ program's import convention; through this chain they ship a mirrored track with the sun 180 deg off. Set both in tracks/$TRACK/track.config.json (a banked road_profile changes sign with mirror_x: profile.py)."
  exit 2
fi

# =============================================================================================================
# the chain
# =============================================================================================================
step "sync inputs airoso -> workshop ($PROJ)"
mkdir -p "$PROJ/data"
for f in ${IN_REQ[@]+"${IN_REQ[@]}"}; do mkdir -p "$(dirname "$PROJ/$f")"; cp "$SRC/$f" "$PROJ/$f"; done
for f in ${IN_OPT[@]+"${IN_OPT[@]}"}; do
  [ -f "$SRC/$f" ] && { mkdir -p "$(dirname "$PROJ/$f")"; cp "$SRC/$f" "$PROJ/$f"; }
done
for g in ${IN_GLOB[@]+"${IN_GLOB[@]}"}; do      # e.g. the TreeFX models (gitignored, personal use)
  d="$(dirname "$g")"; mkdir -p "$PROJ/$d"
  for f in "$SRC"/$g; do [ -f "$f" ] && cp "$f" "$PROJ/$d/"; done
done
for d in ${IN_DIR[@]+"${IN_DIR[@]}"}; do
  [ -d "$SRC/$d" ] && { mkdir -p "$PROJ/$d"; cp -r "$SRC/$d/." "$PROJ/$d/"; }
done
# airoso's own assets a track names (ship.json sync_in.assets, under assets/): the same relative path in the project, every
# one required — Lake Murray's house textures, which its engine does not carry (ledger 0065; track.config.json texture_overrides)
for f in ${IN_ASSET[@]+"${IN_ASSET[@]}"}; do
  [ -f "$AIROSO/$f" ] || { echo "ship.json sync_in.assets names $f but airoso has no $AIROSO/$f"; exit 1; }
  mkdir -p "$(dirname "$PROJ/$f")"; cp "$AIROSO/$f" "$PROJ/$f"
done
# ledger 0099 (opt-in, ship.json sync_in.seed): what an EMPTY workshop lacks and airoso holds — copied only where the project
# has no file yet, never over a workshop's own; every seed must exist in airoso and none may be a Git LFS pointer (an
# un-pulled loop.blend is 130 bytes of text: the prep would open no blend)
if [ ${#IN_SEED[@]} -gt 0 ]; then
  n_seeded=0; n_kept=0; n_differ=0
  for f in "${IN_SEED[@]}"; do
    [ -f "$SRC/$f" ] || { echo "ship.json sync_in.seed names $f but airoso has no $SRC/$f"; exit 1; }
    sig=""; IFS= read -r -n 23 sig < "$SRC/$f" || true      # the pointer's first 23 bytes (read, not a pipe: NUL-safe)
    if [ "$sig" = "version https://git-lfs" ]; then
      echo "ship.json sync_in.seed: $SRC/$f is a Git LFS pointer, not the file (run git lfs pull in airoso)"; exit 1
    fi
    if [ -e "$PROJ/$f" ]; then
      n_kept=$((n_kept + 1))
      if ! cmp -s "$SRC/$f" "$PROJ/$f"; then n_differ=$((n_differ + 1)); echo "  seed kept the workshop's own $f (it differs from airoso's)"; fi
    else
      mkdir -p "$(dirname "$PROJ/$f")"; cp "$SRC/$f" "$PROJ/$f"; n_seeded=$((n_seeded + 1))
    fi
  done
  echo "  seeds: $n_seeded copied from airoso, $n_kept kept as the workshop had them ($n_differ of those differ from airoso's)"
fi
# the declared layouts drive every per-layout step below (never a hand-typed list)
LAYOUT_IDS=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(' '.join(str(l['id']) for l in d['layouts']))" "$PROJ/track.config.json")
RACE_IDS=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(' '.join(str(l['id']) for l in d['layouts'] if l.get('race_furniture')))" "$PROJ/track.config.json")
STREET_IDS=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(' '.join(str(l['id']) for l in d['layouts'] if not l.get('race_furniture')))" "$PROJ/track.config.json")
BARE_RACE_IDS=$(pyq "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); print(' '.join(str(l['id']) for l in d['layouts'] if l.get('kind')=='race' and not l.get('race_furniture')))" "$PROJ/track.config.json")
BARE_RACE_IDS="${BARE_RACE_IDS%$'\r'}"
SLUG=$(pyq "import json,sys; print(json.load(open(sys.argv[1],encoding='utf-8'))['slug'])" "$PROJ/track.config.json")
INSTALL_FOLDER=$(pyq "import json,sys; print(json.load(open(sys.argv[1],encoding='utf-8')).get('install_folder') or '')" "$PROJ/track.config.json")
LAYOUT_IDS="${LAYOUT_IDS%$'\r'}"; RACE_IDS="${RACE_IDS%$'\r'}"; STREET_IDS="${STREET_IDS%$'\r'}"; SLUG="${SLUG%$'\r'}"; INSTALL_FOLDER="${INSTALL_FOLDER%$'\r'}"
case "$SLUG" in ""|*[!a-z0-9_]*) echo "track.config.json slug '$SLUG' is not a file-name slug"; exit 2;; esac
case "$INSTALL_FOLDER" in ""|*[!A-Za-z0-9_]*) echo "track.config.json install_folder '$INSTALL_FOLDER' missing or not a folder name (plan A11)"; exit 2;; esac
echo "layouts: $LAYOUT_IDS   (race furniture: $RACE_IDS; street: $STREET_IDS; street AI = $STREET_AI)"
# ledger 0054 LAPS (ported from tools/ship_sd.sh 2026-11-04, Phase 2): the laps the race layouts name (layouts[].lap +
# race.laps.<lap>; none on any config today), whether any race layout still drives the mainline, and per race layout
# its COMMON race kn5 (RK) and its declaration (BB) — scripts/geometry/race_lap.py. With no lap declared: LAP_IDS
# empty, HAS_MAIN 1, RK = <slug>_race.kn5 and BB = barrier_bands.json for every race layout — every step as before.
# the laps that carry a common race set: those a FURNISHED race layout names (race_lap.furnished_lap_ids; a bare lap, Pikes
# Peak's road course and infield, is the road's own lanes: split_exports writes it no loop_race_<lap>.blend and nothing
# below has a curb strip to verify, export or sync for it; ledger 0085). Lake Murray's laps are all furnished: unchanged
LAP_IDS=$(pyq "import json,sys; from scripts.geometry import race_lap as L; print(' '.join(L.furnished_lap_ids(json.load(open(sys.argv[1],encoding='utf-8')))))" "$PROJ/track.config.json")
HAS_MAIN=$(pyq "import json,sys; from scripts.geometry import race_lap as L; print(1 if None in L.groups(json.load(open(sys.argv[1],encoding='utf-8'))) else 0)" "$PROJ/track.config.json")
LAP_IDS="${LAP_IDS%$'\r'}"; HAS_MAIN="${HAS_MAIN%$'\r'}"
for lap in $LAP_IDS; do case "$lap" in *[!a-z0-9]*) echo "track.config.json layouts[].lap '$lap' is not a lap token"; exit 2;; esac; done
declare -A RK BB
while read -r lid rk bb; do [ -n "$lid" ] && RK[$lid]=$rk && BB[$lid]=$bb; done < <(pyq "import json,sys
from scripts.geometry import race_lap as L
d=json.load(open(sys.argv[1],encoding='utf-8'))
for lo in d['layouts']:
    if lo.get('race_furniture'):
        lap=L.lap_of(lo); print(lo['id'], d['slug']+('_race.kn5' if not lap else '_race_%s.kn5'%lap), L.bands_file(lap))" "$PROJ/track.config.json" | tr -d '\r')   # (Windows python prints CRLF into the pipe; read keeps the CR)
if [ -n "$LAP_IDS" ]; then echo "laps: $LAP_IDS (mainline race layouts: $HAS_MAIN) — $(for lid in $RACE_IDS; do printf '%s->%s ' "$lid" "${RK[$lid]}"; done)"; fi
# a D4 variant run (SHIP_VARIANT): the variant's verge into the WORKSHOP config (never airoso's), its folder and name
if [ -n "$VARIANT" ]; then
  VLINES=$(pyq "import json,re,sys
p=sys.argv[1]; d=json.load(open(p,encoding='utf-8')); v=d['drive1_variants'][sys.argv[2]]
out=[]
for k in ('install_folder','ui_name_prefix'):
    s=str(v.get(k) or '')
    if not re.fullmatch(r'[^\t\r\n\x00-\x1f]{0,240}',s): sys.exit('drive1_variants.%s.%s is not one line of text'%(sys.argv[2],k))
    out.append(k+'\t'+s)
w=v.get('road_profile.verge_m')
if w is not None:
    d.setdefault('road_profile',{})['verge_m']=float(w); out.append('verge_m\t%s'%float(w))
    json.dump(d,open(p,'w',encoding='utf-8'),indent=2)
print('\n'.join(out))" "$PROJ/track.config.json" "$VARIANT") || exit 2
  while IFS=$'\t' read -r k v; do
    v="${v%$'\r'}"
    case "$k" in install_folder) [ -z "$v" ] || INSTALL_FOLDER="$v";; ui_name_prefix) [ -z "$v" ] || UI_PREFIX="$v";; verge_m) echo "  road_profile.verge_m $v m (the variant's) written into $PROJ/track.config.json";; esac
  done <<< "$VLINES"
  case "$INSTALL_FOLDER" in ""|*[!A-Za-z0-9_]*) echo "drive1_variants.$VARIANT.install_folder '$INSTALL_FOLDER' is not a folder name"; exit 2;; esac
  echo "D4 variant $VARIANT: install folder $INSTALL_FOLDER, installed as '$UI_PREFIX - <layout>'; this run never syncs back"
fi
if [ -n "$FROM" ]; then echo "--from $FROM: every step before it is skipped (the sync-in ran above; every gate runs)"; fi
if [ "$REQUIRE_RACE" = 1 ] && [ -z "$RACE_IDS" ]; then echo "no race layout declared — ship.json says this chain is the three-version chain (ledger 0047)"; exit 2; fi
if [ -n "$RACE_IDS" ]; then
  case " ${AUTHOR[*]:-} " in *" race_author "*) ;; *) echo "layouts $RACE_IDS declare race_furniture but ship.json steps.author has no race_author — they would ship without it"; exit 2;; esac
fi
# ledger 0054 Phase 2 step 2g: verify_race's scenery check (G) reads data/signs.local.json, which the signs step writes —
# signs after race_verify judged the LAST run's plates (the PC's re-used workshop stopped at G on 33 stale plates)
case " ${AUTHOR[*]:-} " in
  *" race_verify "*" signs "*) echo "ship.json steps.author: race_verify runs before signs — it would read the last run's data/signs.local.json; list signs before race_verify"; exit 2;;
esac

if [ "$SKIP_BLEND" = 0 ]; then
  for n in ${DRAFT[@]+"${DRAFT[@]}"}; do
    if [ "$DRAFT_ONLY" = 1 ] && ! is_data_step "$n"; then
      echo; echo "DRAFT ONLY: stopping before '$n' (the first draft step that needs Blender). Nothing synced back, nothing installed ($PROJ)."
      exit 0
    fi
    run_step draft "$n"
  done
fi
if [ "$DRAFT_ONLY" = 1 ]; then
  echo; echo "DRAFT ONLY: the draft's data steps ran. Nothing synced back, nothing installed ($PROJ)."
  exit 0
fi

for n in ${AUTHOR[@]+"${AUTHOR[@]}"}; do run_step author "$n"; done
for n in "${PREP[@]}"; do run_step prep "$n"; done

if [ "$DRY" = 1 ]; then
  echo; echo "DRY RUN: stopping before the kn5 exports. Would now run, in order:"
  echo "  ship: ${SHIP[*]:-none}"
  echo "  gate: ${GATE[*]:-none}"
  echo "  -> sync outputs -> install ($AC/$INSTALL_FOLDER; layouts $LAYOUT_IDS)."
  echo "  Nothing exported, nothing synced back, nothing installed ($PROJ)."
  exit 0
fi

for n in ${SHIP[@]+"${SHIP[@]}"}; do run_step ship "$n"; done

# A verdict from an earlier run is not this run's verdict: every per-layout gate file is removed before the gates
# run, so a gate that does not run reads as "not run" (red), never as last time's pass.
for lid in $LAYOUT_IDS; do rm -f "$PROJ/data/drive_test.$lid.json"; done
rm -f "$PROJ/data/verify_mouths.json" "$PROJ/data/rib_check.json" "$PROJ/data/house_seat_check.json"
for lid in $RACE_IDS; do rm -f "$PROJ/data/audit.$lid.json" "$PROJ/data/no_route.$lid.json" "$PROJ/data/track.$lid.obj"; done
rm -f "$PROJ/data/track.race.obj" "$PROJ/data/audit.race.json"
DT_S=0; AU_S=0; DT_R=0; AU_R=0; NR_R=0; DT_L=0; KG=0
for n in ${GATE[@]+"${GATE[@]}"}; do "gate_$n"; done
# a race layout red on its OWN gates is never installed, --force-install or not
RACE_RED=$(pyq "import json,os,sys
d=json.load(open(sys.argv[1],encoding='utf-8')) if os.path.exists(sys.argv[1]) else {}; rows=d.get('layouts') or {}; bad=[]
for lid in sys.argv[3:]:
    r=rows.get(lid) or {}; why=[]
    if r.get('fail') is None: why.append('drive_test not run')
    if (r.get('barrier_missing') or 0)>0: why.append('barrier_missing %s'%r.get('barrier_missing'))
    if (r.get('obstruction_stations') or 0)>0: why.append('obstruction_stations %s'%r.get('obstruction_stations'))
    p=os.path.join(sys.argv[2],'no_route.%s.json'%lid)
    if not os.path.exists(p): why.append('no_route not run')
    else:
        n=json.load(open(p,encoding='utf-8'))
        if n.get('fail') is not False or (n.get('leak_cells') or 0)>0 or n.get('blocked') or n.get('forbidden_reached') or n.get('spawns_unreached'):
            why.append('no_route FAIL (leak_cells %s, blocked %s, forbidden_reached %s, spawns_unreached %s)'%(n.get('leak_cells'),
                       len(n.get('blocked') or []), len(n.get('forbidden_reached') or []), len(n.get('spawns_unreached') or [])))
    if why: bad.append(lid+'['+'; '.join(why)+']')
print(' '.join(bad))" "$PROJ/data/drive_test.json" "$PROJ/data" $RACE_IDS)
RACE_RED="${RACE_RED%$'\r'}"

# expand {id} / {race} / {lap} in a ship.json sync_out path: one path per line ({lap}: every lap a race layout names,
# ledger 0054 — none on a config without laps, so such a path expands to nothing)
expand() {
  local p="$1" lid
  case "$p" in
    *"{id}"*) for lid in $LAYOUT_IDS; do printf '%s\n' "${p//"{id}"/$lid}"; done;;
    *"{race}"*) for lid in $RACE_IDS; do printf '%s\n' "${p//"{race}"/$lid}"; done;;
    *"{lap}"*) for lid in $LAP_IDS; do printf '%s\n' "${p//"{lap}"/$lid}"; done;;
    *) printf '%s\n' "$p";;
  esac
}
if [ "$SCRATCH" = 1 ]; then
  step "sync outputs workshop -> airoso: SKIPPED"
  echo "the project is a scratch copy or a rehearsal ($PROJ; ship.json $SPEC), not the workshop ($WS_PROJ): its outputs"
  echo "stay in the scratch copy — only the workshop feeds $SRC."
else
step "sync outputs workshop -> airoso"
if [ -n "$VARIANT" ]; then
  # a D4 variant run (SHIP_VARIANT) never syncs back: its config carries the variant's verge, its outputs stay in the
  # workshop; only the config's own build (no SHIP_VARIANT) feeds airoso
  echo "SKIPPED: SHIP_VARIANT=$VARIANT — a D4 variant's build stays in the workshop ($PROJ); only the config's own build feeds $SRC."
else
for p in ${OUT_REQ[@]+"${OUT_REQ[@]}"}; do
  while IFS= read -r q; do mkdir -p "$(dirname "$SRC/$q")"; cp "$PROJ/$q" "$SRC/$q"; done < <(expand "$p")
done
for p in ${OUT_FILE[@]+"${OUT_FILE[@]}"}; do
  while IFS= read -r q; do
    if [ -f "$PROJ/$q" ]; then mkdir -p "$(dirname "$SRC/$q")"; cp "$PROJ/$q" "$SRC/$q"; fi
  done < <(expand "$p")
done
for i in ${OUT_MAP_FROM[@]+"${!OUT_MAP_FROM[@]}"}; do
  if [ -f "$PROJ/${OUT_MAP_FROM[$i]}" ]; then mkdir -p "$(dirname "$SRC/${OUT_MAP_TO[$i]}")"; cp "$PROJ/${OUT_MAP_FROM[$i]}" "$SRC/${OUT_MAP_TO[$i]}"; fi
done
for p in ${OUT_DIR[@]+"${OUT_DIR[@]}"}; do
  while IFS= read -r q; do
    if [ -d "$PROJ/$q" ]; then rm -rf "$SRC/$q"; mkdir -p "$(dirname "$SRC/$q")"; cp -r "$PROJ/$q" "$SRC/$q"; fi
  done < <(expand "$p")
done
for p in ${OUT_RM[@]+"${OUT_RM[@]}"}; do
  while IFS= read -r q; do rm -f "$SRC/$q"; done < <(expand "$p")
done
fi   # SHIP_VARIANT
# gate OBJs (66-78 MB each, regenerable from the kn5s) are never in a sync_out list
fi

if [ "$DT_L" != 0 ]; then
  echo; echo "  NOT INSTALLED: drive_test --line expansion exited $DT_L (the north network's own drive gate; no reference"
  echo "  exists to be 'no worse than', so --force-install does not apply — data/drive_test.expansion.json)"; exit 1
fi
echo; echo "GATES: street drive_test exit $DT_S, street audit exit $AU_S, race drive_test exit $DT_R, race audit exit $AU_R, race no_route exit $NR_R, kn5_ground_check exit $KG"
echo "  race layouts red on their own gates: ${RACE_RED:-none}"
if [ -n "$RACE_RED" ]; then
  echo "  NOT INSTALLED: race layout(s) $RACE_RED fail on their own gates (drive_test barrier_missing / obstruction,"
  echo "  the BUILT no_route containment fill) — no reference exists to be 'no worse than', so --force-install does not"
  echo "  apply (data/drive_test.<id>.json, data/no_route.<id>.json)"; exit 1
fi
# the Lariat Drive-1 road gates (the block above gate_road_inventory): red stops the install unless forced
# each gate's own exit (2026-11-03, ledger 0048: the one D1_G exit printed beside "road inventory, stacked legs" read as
# theirs when only the verdict was red)
echo "  Drive-1 road gates: road inventory exit $D1_RI, stacked legs exit $D1_SL, the Drive-1 verdict exit $D1_V ('-' = not run)"
if [ "$D1_G" != 0 ]; then
  if [ "$FORCE" = 1 ] && [ "$D1_FORCE_OK" != 1 ]; then
    echo "  NOT INSTALLED: --force-install refused — the Drive-1 verdict read this build WORSE than the July reference on a key, or obstruction / floating / soft-top not 0, or (a track declaring gates.drive1.force_exemptions) a red row no declared exemption covers (data/drive1_gates.json force_install_why_not)"; exit 1
  elif [ "$FORCE" = 1 ]; then
    echo "  --force-install: past the Drive-1 road gates RED (the verdict allows it: no key worse than the July reference, or every red reason a declared exemption — data/drive1_gates.json force_exemptions)"
  else
    echo "  NOT INSTALLED (Kevin never loads a build the machine failed): Drive-1 road gates red (data/road_inventory.json, data/stacked_legs.json, data/drive1_gates.json)"; exit 1
  fi
fi
if [ "$DT_S" != 0 ] || [ "$AU_S" != 0 ] || [ "$DT_R" != 0 ] || [ "$AU_R" != 0 ] || [ "$NR_R" != 0 ] || [ "$KG" != 0 ]; then
  if [ "$NR_R" != 0 ]; then
    echo "  NOT INSTALLED: no_route exited $NR_R (2 = an input error: the containment verdict could not be computed)"; exit 1
  elif [ "$FORCE" = 1 ] && [ "${SF_RAN:-0}" = 1 ] && [ "$D1_FORCE_OK" != 1 ]; then
    # ledger 0085: a port that runs the stage_force gate is forced only where Kevin's declared force covers every red
    # drive_test row (data/stage_force.json force_install_ok); until now its verdict was recorded but not read here
    echo "  NOT INSTALLED: --force-install refused — Kevin's declared force does not cover every red row (data/stage_force.json why_not)"; exit 1
  elif [ "$FORCE" = 1 ] && [ "${SF_RAN:-0}" = 1 ] && { [ "$AU_S" != 0 ] || [ "$DT_R" != 0 ] || [ "$AU_R" != 0 ] || [ "$KG" != 0 ]; }; then
    echo "  NOT INSTALLED: --force-install refused — a declared force covers drive_test rows only, and the audit / race gates / kn5_ground_check are red"; exit 1
  elif [ "$FORCE" = 1 ]; then
    echo "  --force-install: installing RED (caller asserts no metric is worse than the reference)"
  else
    echo "  NOT INSTALLED (Kevin never loads a build the machine failed)"; exit 1
  fi
fi
if [ "$INSTALL" = 1 ] && [ "$SCRATCH" = 1 ]; then
  step "install: SKIPPED"
  echo "the project is a scratch copy or a rehearsal ($PROJ): never installed — only $WS_PROJ reaches $AC. The built"
  echo "folder is $PROJ/build/$SLUG (load it by hand if you mean to)."
elif [ "$INSTALL" = 1 ]; then
  step "install: $AC/$INSTALL_FOLDER (layouts $LAYOUT_IDS; previous build parked in $ARCHIVE/<stamp>/)"
  # Assetto Corsa holding the folder makes the park (mv) fail half-way: refuse while acs.exe runs. Content Manager may
  # stay open — Kevin, 2026-10-27: "you can install when that's running just not while AC is driving the track" (CM
  # does not lock the track files; a running acs.exe does). Until 2026-10-29 CM was refused too.
  if command -v tasklist >/dev/null 2>&1; then
    RUNNING=$(tasklist //FO CSV //NH 2>/dev/null | grep -i -E '^"(acs[.]exe|acs_x86[.]exe)"' | cut -d, -f1 | tr '\n' ' ' || true)
    if [ -n "$RUNNING" ]; then echo "NOT INSTALLED: close $RUNNING first (Assetto Corsa holds the track folder; Content Manager may stay open)"; exit 1; fi
  else
    echo "(tasklist not found — make sure Assetto Corsa is not running; Content Manager may stay open)"
  fi
  B="$PROJ/build/$SLUG"
  # the folder's shape follows the layout count (scripts/ac/track_folder.py): ONE layout = AC's single-config shape,
  # models.ini + ui/ui_track.json; more = models_<id>.ini + ui/<id>/ui_track.json per layout (Exotics' first install,
  # 2026-10-29, stopped on "missing models_full.ini" with a complete single-layout folder beside it)
  read -r -a _LAYOUTS <<< "$LAYOUT_IDS"; N_LAYOUTS=${#_LAYOUTS[@]}
  if [ "$N_LAYOUTS" = 1 ]; then
    [ -f "$B/models.ini" ] || { echo "missing $B/models.ini (one layout: track_folder packs models.ini, not models_$LAYOUT_IDS.ini)"; exit 1; }
  else
    for lid in $LAYOUT_IDS; do [ -f "$B/models_$lid.ini" ] || { echo "missing $B/models_$lid.ini"; exit 1; }; done
  fi
  STAMP=$(date +%Y-%m-%d_%H%M%S)
  for old in "$INSTALL_FOLDER" "${INSTALL_FOLDER}_prev"; do
    if [ -d "$AC/$old" ]; then mkdir -p "$ARCHIVE/$STAMP"; mv "$AC/$old" "$ARCHIVE/$STAMP/$old"; echo "parked $old in $ARCHIVE/$STAMP/"; fi
  done
  cp -r "$B" "$AC/$INSTALL_FOLDER"
  # the installed name: <ship.json ui_name_prefix> + an em dash + the layout's name (prefix passed as an argument);
  # one layout: ui/ui_track.json, the layout's name or, undeclared, the track's name (Exotics: "doooom Nevada — Nevada Nights")
  pyq "import json,glob,os,sys
cfg=json.load(open(sys.argv[1],encoding='utf-8'))
layouts=cfg['layouts']
names={str(lo['id']): lo.get('name', lo['id']) for lo in layouts}
seen=[]
if len(layouts)==1:
    lo=layouts[0]; p=os.path.join(sys.argv[2],'ui','ui_track.json')
    if not os.path.exists(p): raise SystemExit('installed folder lacks ui/ui_track.json (one layout: the single-config shape)')
    d=json.load(open(p,encoding='utf-8'))
    d['name']=sys.argv[3]+' '+chr(8212)+' '+str(lo.get('name') or cfg.get('name') or lo['id'])
    json.dump(d,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)
    seen.append(str(lo['id']))
    print('installed:',d['name'],d.get('version'))
else:
  for p in sorted(glob.glob(os.path.join(sys.argv[2],'ui','*','ui_track.json'))):
    lid=os.path.basename(os.path.dirname(p))
    d=json.load(open(p,encoding='utf-8'))
    d['name']=sys.argv[3]+' '+chr(8212)+' '+names[lid]
    json.dump(d,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)
    seen.append(lid)
    print('installed:',d['name'],d.get('version'))
missing=sorted(set(names)-set(seen))
if missing: raise SystemExit('installed folder lacks ui/<id>/ui_track.json for %s'%missing)" "$PROJ/track.config.json" "$AC/$INSTALL_FOLDER" "$UI_PREFIX"
fi
echo; echo "SHIP OK"
