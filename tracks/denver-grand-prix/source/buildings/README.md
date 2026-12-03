# Denver GP downtown buildings, pass 1 (measured footprints and heights)

By claude-dgp-data (Claude Opus 5.5, Mac), 2026-11-25. Kevin asked for "as many of the downtown buildings modeled as possible".

- Branch: `claude/dgp-downtown-buildings`, local only, on Drive 2 `9795c929`.
- Scope: this is a **plan** pass. It produced `source/bespoke/buildings.json`, the file that `tools/author_bespoke_blend.py` "blocks" stands. Nothing has been stood in Blender, exported, gated or installed; that is Codex's lane.

> **2026-12-03: the footprints here are now DRCOG's native rings, in the track frame.** The 11-25 pass took them from the
> map service as WGS 84, which stands 1.12 m off the road, the aerial and the lidar. See "The frame" below. The counts and
> tables of this first part are the 11-25 pass's own, made with the rings as served, unless a line says otherwise.

## Result

**903 buildings (2,203 roof-level polygons) are planned.** Every height is measured: `heights by source {'height': 2203}`, none invented. The tallest is 218.5 m (714 ft, Republic Plaza).

| Class (planner) | Polygons | Height p50 | Max | Form and skin (by class, `[invented]` in `tools/plan_buildings.py`) |
|---|---|---|---|---|
| commercial | 1,669 | 18.3 m | 218.5 m | flat roof with parapet, tilt-up |
| shed (DRCOG Garage/Shed, small Misc) | 261 | 3.1 m | 7.6 m | low gable, metal |
| house (Residential under 350 m² and under 12 m) | 178 | 5.5 m | 9.5 m | hip, siding |
| apartments (other Residential) | 62 | 9.6 m | 46.6 m | flat roof with parapet, stucco |
| industrial (DRCOG Parking Structure) | 33 | 17.7 m | 49.1 m | flat, tilt-up |

**Roof colour class.** Read off the 2023-09-25 NAIP: dark 906, tan 769, white 350, shingle 178 with the rings as served.
With the native rings (2026-12-03): dark 859, tan 787, white 379, shingle 178; 157 polygons changed class, read 1.12 m from
where they were read before. The class is a coarse reading either way.

### By distance from the lap (Drive 2 `gate_centerline`)

| Within (m) | Polygons | Buildings | Lidar agrees | Uncovered | Disagrees | Post-2020 | 30 m or taller |
|---|---|---|---|---|---|---|---|
| 0–30 | 223 | 103 | 162 | 19 | 42 | 9 | 41 |
| 30–60 | 234 | 109 | 160 | 29 | 45 | 4 | 31 |
| 60–100 | 317 | 147 | 208 | 49 | 60 | 6 | 57 |
| 100–150 | 325 | 154 | 228 | 40 | 57 | 7 | 78 |
| 150–250 | 376 | 214 | 197 | 116 | 63 | 11 | 73 |
| 250–400 | 313 | 144 | 91 | 192 | 30 | 2 | 106 |
| over 400 | 415 | 199 | 32 | 377 | 6 | 0 | 122 |

The roofprint extent is the lap's bounding box plus 125 m (Codex's `fetch-denver-planimetry.py`), so the far rows stop at that box.

## Sources

**Footprints and heights: DRCOG Building Roofprints 2024** (CC BY 3.0, <https://data.drcog.org/MapDetail/building-roofprints-2024>). These are stereo-compiled in 3D from the 2024 aerial:
- one polygon per roof level;
- height in feet, "for pitched roofs the highest point", over the building's common lowest point;
- outlines at the eaves.

Tiers of one building share `Building_ID` and never overlap: a podium carries a hole where its tower stands. That is why `plan_denver.py` turns off the planner's same-building dedupe; with it on, every tower over a podium would be dropped.

**Check: USGS 3DEP `CO_DRCOG_2_2020`**, flown 2020-05-27. 180 EPT tiles near the lap, 7.58 M points, with no building class. Roofs are read as single non-ground returns at least 0.75 m inside the walls, outside the holes. Ground is the class-2 median 1–15 m outside, excluding other roofprints.

Results:
- **agree: 1,082** polygons. Lidar p95 minus DRCOG is −1.7 / −0.1 / +1.1 m at p10 / p50 / p90, which is the evidence that DRCOG's heights stand.
- **uncovered: 829.** The tiles are corridor nodes, so far blocks rest on DRCOG alone.
- **lidar_high: 188.** Median +8.7 m; small polygons next to towers, where a leaning façade's returns land inside the polygon. Only 24 are high at p50 too; 8 of those are within 60 m of the lap (`drcog99`, `drcog100`, `drcog2074`, `drcog13960`, `drcog14398`, `drcog321811`, `drcog323229`, `drcog1253254`). They stand at DRCOG 2024; review them.
- **lidar_low: 73.** Sparse or mixed returns over tall polygons.
- **no_roof_2020: 46.** This is the era flag below.

**Roof colour.** NAIP `co_m_3910417_nw` plus `co_m_3910524_ne`, 2023-09-25, 0.3 m, merged. The merged file is kept outside the repo (`airoso-data/denver-grand-prix/naip/naip_20230925_merged.jpg`, 12 MB).

## Held: 12 polygons, not planned (`drcog.held.json`)

- **Colorado State Capitol** (`Building_ID` 334163, 4 tiers) and **McNichols Building** (334350): already authored. Their models are in the Drive 2 Preview.
- **Colorado Convention Center**, 5 polygons of building 7353 that lie over Drive 1's built road (67–2,361 m²). The main roof alone is 59,223 m² with 2,361 m² over Stout. The **other 20 polygons of 7353 stand.** The held roof needs Stout's passage cut through it, which goes with Codex's Stout appearance study.
- 2 DRCOG **Foundation/Ruin** records: construction sites with no building.

## Era: decided (PLAN D8)

**Kevin, 2026-11-25: "Mix them so newest you have for everything."** The newest source wins per item. For buildings that is DRCOG 2024, so the 39 `post_2020` rows below stand. The flag stays only as provenance.

### The 39 post-2020 rows

**39 standing polygons have no roof in the May 2020 lidar.** Bare-ground returns inside their walls show they were built between 2020 and 2024: 22 added (A), 13 unchanged since 2022 (NC), 4 modified (M).
- **Near the lap:** 13 within 60 m. Most are a new row of small garages or townhomes near the lap, plus a 23 m and a 17 m commercial block (`Building_ID` 1591826) 11 m from the lap.
- **Far:** four towers of 107–134 m, more than 180 m out.

They stand, flagged `post_2020` in `drcog.table.json` and in each row's `_h`.

## Known simplifications

- **Courtyards.** The cache schema keeps outer rings only. 13 polygons have a courtyard (a hole no other tier fills), 4,576 m² in total, and it is roofed over at the polygon's height. This is invisible from the street.
- **Roof forms** are by class, not by roof. `tools/lidar_roof_forms.py` (ledger 0083 pass 4) could fit them where the lidar covers, in a pass 2.
- **Landmarks** stand as measured massing only. The City and County Building, Art Museum, Central Library and Convention Center wait on bespoke passes (DOSSIER §8 P4).

## Reproduce

```bash
python -I tracks/denver-grand-prix/source/buildings/drcog_buildings.py --roofprints <BUILDING_ROOFPRINTS.geojson> \
  --lidar <denver-grand-prix/lidar> --road <denver-atlas-fit.npz> --lap tracks/denver-grand-prix/data/gate_centerline.json \
  --out tracks/denver-grand-prix/source/buildings
# 2026-12-03: the line above writes the table and the AS-SERVED cache (drcog.cache.served.json). The plan's cache is native:
python tracks/denver-grand-prix/source/buildings/native_roofprints.py tracks/denver-grand-prix <PLAYBOX's native delivery>
python tracks/denver-grand-prix/source/buildings/check_registration.py tracks/denver-grand-prix
python tracks/denver-grand-prix/source/buildings/plan_denver.py tracks/denver-grand-prix source/buildings/plan.json
python tracks/denver-grand-prix/source/buildings/check_against_road.py tracks/denver-grand-prix <out.json> main=<...> pr71=<...>
python -I tracks/denver-grand-prix/source/buildings/preview_buildings.py tracks/denver-grand-prix source/buildings/plan.json <out>
```

Use the lidar venv (laspy, lazrs, pyproj, scipy) for the first line. The road triangles are the ones the furniture-boundary
audit uses. The other lines need the repo's own environment (shapely for the road check; `--verify-proj` alone needs pyproj).

## For Codex: standing them

Add `{"file": "source/bespoke/buildings.json", "auto": true}` to `scenery.bespoke.blocks` and run the author's "blocks" step. Colliders go only where fine ground reaches (60 m), and far footprints become `FARBLOCK_*`.

Then gate with `house_seat`, `drive_test` and `kn5_ground_check`. **Watch two things:**
1. **The author's 35 % dropped-footprint cap.** 829 polygons are far from Drive 1's ground, so check the blocks step's count before trusting the run.
2. **Tile and frame budget** at 2,203 footprints: Lake Murray stood 7,600.

## 2026-12-02: carried onto a branch from main, and checked against today's road

The pass above lived only in a local git bundle (branch `claude/dgp-downtown-buildings`, `d2da1eab`, two commits on Drive 2
`9795c929`, never pushed). Its nine files are carried here unchanged except for two machine paths:
- `plan.json` `image` is now relative to the track (`source/buildings/naip_20230925_merged.jpg`, not in the repo, 12 MB);
- `preview_buildings.py` takes the roofprint file as an optional fourth argument instead of a fixed path.

Still nothing is stood, exported, gated or installed by this folder. The planned file `source/bespoke/buildings.json` carries
the planner's class forms and skins (`flat_parapet` + tilt-up, hip + siding, gable + metal), which `tools/plan_buildings.py`
marks `[invented]`: it must not be stood as it is. Its footprints, heights and sources are the measured part.

### The road moved since 11-25: `check_against_road.py` -> `road_check.json`

`python tracks/denver-grand-prix/source/buildings/check_against_road.py tracks/denver-grand-prix <out.json> main=<centerline.local.json>,<connectors.local.json> pr71=<...>`

Every planned polygon's least distance to the edge of the built ribbon (centre line widened by half of `widths_m`; the side
streets' stubs the same way, their widths `[invented]` by class), on main (`d9666378`, 0.2.0) and on PR #71's lap
(`834797bf`: the reviewed kerbs of areas 1, 4, 5 and the Kalamath branch's real kerb). Footprints go to the track frame as
the build puts them there (the centre line file's origin, `scripts.geometry.projection`'s series).

| | main (0.2.0) | PR #71 | main, rings as served (superseded) | PR #71, as served (superseded) |
|---|---|---|---|---|
| Lap points | 2,184 | 2,185 | 2,184 | 2,185 |
| Polygons touching or overlapping the lap ribbon | **4** | **4** | 5 | 4 |
| On a side-street stub only | 0 | 0 | 0 | 0 |
| Within 3 m of the ribbon | **38** | **39** | 34 | 34 |
| Within 60 m | **516** | **516** | 513 | 513 |

The first two columns are the native rings (run 2026-12-03); the last two are the earlier runs, kept to show what changed.

- **The ones that touch**, by how far they reach into the ribbon, the same four on both laps: `drcog13631` (building
  13256, 64.3 m tall) 0.28 m; `drcog8` (building 9, 5.8 m) 0.13 m on main and 0.15 m on PR #71; `drcog11192` (building
  11017, 9.1 m) 0.04 m; `drcog16564` (building 16077, 12.2 m) 0.02 m. At these sizes it is the ribbon's width against a
  roofprint drawn at the eave, not a building in the street, but the author refuses a footprint on the paved: each needs
  a look before it stands.
- **What the frame changed.** With the rings as served the list was `drcog13631` 0.33 m, `drcog10811` 0.19 m, `drcog15684`
  0.07 m, `drcog11192` 0.01 m and, on main only, `drcog13964` 0.01 m. Three of those five no longer touch (`drcog10811`,
  `drcog15684`, `drcog13964`), two touch that did not (`drcog8`, `drcog16564`), and the tower `drcog13631` still does.
  PLAYBOX Codex's own measurement of the first five against the exported road MESH with native rings agrees on the three
  that cleared (0.26 m, 0.94 m and 0.67 m clear) and on the tower (4.4 m² still over the mesh), and has `drcog11192`
  0.07 m clear where this ribbon has it 0.04 m in: the ribbon is the centre line widened by a width, not the mesh.
- **46 polygons moved by more than 0.5 m** between the two laps, all further from the road on PR #71: building 13548 by
  1.2–3.1 m (17 polygons, beside the Kalamath branch, whose west kerb came in), building 14352 by 0.9–1.9 m (15),
  building 16059 by 1.6–3.0 m (4, at 142–149 m) and smaller groups. The pilot block is among them: `drcog190`
  3.13 -> 4.36 m and `drcog103` 8.47 -> 9.43 m (area 1's north kerb). With the rings as served those read 3.81 -> 5.06 m
  and 9.23 -> 10.16 m: the block is 0.7 m nearer Colfax than the first runs said. The full list is in `road_check.json`.
- The held list (`drcog.held.json`) was not re-derived: the five Convention Center polygons over the road have no row in
  the cache, so this check cannot see them. They stay held. (The native set has their rings; they are not carried.)
- **A projection difference in the 11-25 pass's own numbers.** `drcog_buildings.py` and `preview_buildings.py` turn lon/lat
  into metres with a two-term series; the build uses `scripts.geometry.projection`'s. The two differ by 0.87 m in east at the
  lap's west end (1,637 m from the origin) and 0.15 m at its east end. So the table's `lap_distance_m` and `on_road_m2`, and
  the held test built on them, are off by up to that much far from the origin, on top of the frame. This check uses the
  build's series.

### The frame: native rings, and the audits' vector as a cross-check (2026-12-03)

**The track frame is NAD83(2011) longitude and latitude written down as WGS 84.** The built road, the 2022 aerial, the
2020 lidar and the reviewed kerb lines are in it. DRCOG's map service, asked for WGS 84 (`outSR=4326`), takes its native
EPSG:6428 through NAD83 to ITRF00 (epoch 1997.0), so everything served that way stands **0.866 m west and 0.713 m north**
of that frame (1.12 m). The 11-25 pass's roofprints came that way. So did the holes PLAYBOX restored and its first roof
audit.

**What the plan uses now: DRCOG's native rings.** PLAYBOX Codex fetched all 2,218 roofprints with their 213 holes in the
service's native spatial reference (bridge request 94, delivery continuity 2497): each ring as state-plane feet and as a
track-frame copy made with the inverse Lambert projection and no datum shift. `native_roofprints.py` writes
`drcog.cache.json` from them, and every row says so: `"frame": {"served_as": "track-frame", "how": "DRCOG native
EPSG:6428, no datum shift (drcog.native.provenance.json)"}`. The delivery is not in the repo (4.0 MB, another agent's
work); `drcog.native.provenance.json` names its six files by sha256 and the step refuses any other file. DRCOG Building
Roofprints 2024, CC BY 3.0.

| File | What it is |
|---|---|
| `drcog.cache.json` | the plan's source: 2,206 rows, native rings in the track frame, 197 holes in 152 rows, a `frame` on every row |
| `drcog.cache.served.json` | the 11-25 pass's rings **as served**, kept as fetched (the file that was `drcog.cache.json` until now, byte for byte) |
| `drcog.native.provenance.json` | whose the native rings are, the six sha256 values, the conversion, the checks made here |
| `drcog.registration.json` | the vector between the two placements and its evidence. **Not used to write anything** |
| `native_roofprints.py` | the source step: delivery -> `drcog.cache.json` (`--check` reproduces it, `--verify-proj` re-projects every vertex) |
| `check_registration.py` | the cross-check: the as-served rings moved by the vector against the native rings |

**The cross-check.** The vector is independent of the native fetch, so it tests it. Every vertex of every as-served ring,
moved +0.866 m east and −0.713 m north, against the native vertex of the same index, outer rings and holes:

| Vertices | Distance: median | p95 | Largest | East, vector minus native | North | Over 3 cm |
|---|---|---|---|---|---|---|
| 46,467 in 2,206 rows | 1.1 cm | 1.4 cm | **1.4 cm** | 0.0 cm (0 to 0.9) | 1.1 cm (0 to 1.1) | **0** |

Both files hold 7 decimals of a degree (about a centimetre), so a difference is zero or one step. Also checked here: no
row missing from the native set, no ring with a different vertex count, every Building_ID and height equal to
`drcog.table.json`'s; the native set's 12 polygons with no row are exactly the 12 held ones; and the delivery's track-frame
copy of all 51,618 vertices is within 0.000001 m of this Mac's own inverse projection of the state-plane ring
(EPSG:6428 to EPSG:6318: the projection alone). `tests/tools/test_denver_buildings_frame.py` (13 tests) runs the
cross-check on the committed files and shows it catches one ring left as served (1.12 m) or nudged by hand (17 cm).

**The evidence for the vector** (all in `drcog.registration.json`):

| Who | How | Served minus true, east / north |
|---|---|---|
| The Mac lane's registration audit | DRCOG's 2024 edge of pavement against the lidar's kerb faces, 837 stations of all bearings; the server's nominal shift at the origin | −0.82 ± 0.03 / +0.81 ± 0.03 m measured; **−0.866 / +0.713 m** nominal |
| PLAYBOX Codex's native audit | 639 paired vertices of four other DRCOG layers, served against native | −0.869 / +0.713 m on the grid = −0.865 / +0.718 m in true east and north |
| PLAYBOX Codex's native roofprints | all 2,218 roofprints, served against native | −0.869 / +0.713 m on the grid, every polygon within 0.001 ft |
| The roof-forms lane, from the buildings themselves | as-served roofprints fitted to the lidar's roof outlines (68 buildings) and to the aerial's roof edges (26) | −0.90 / +1.03 m and −0.80 / +0.80 m |

East agrees to centimetres across all four. North runs 0.1–0.3 m larger in the two fits to buildings, inside their
building-to-building spread; the audits' vector stands, and the plan does not depend on it.

**What changed in the plan.** Every one of the 44,183 planned vertices moved 0.857–0.866 m east and 0.711–0.722 m south.
`source/bespoke/buildings.json` was regenerated by `plan_denver.py` from the native cache: the same 2,203 keys in the same
order, each `footprint_lonlat` equal to its cache ring. Besides the footprints, 157 rows changed roof colour class (above),
and the planner's `[invented]` class fields moved on a handful (5 ridge heights by 0.1 m, 2 wall heights and form notes, 3
class notes), which must not be stood anyway.

**What still carries the old frame.**
- `drcog.table.json`: its lidar readings, `lap_distance_m`, `on_road_m2` and the held test were made by the 11-25 pass with
  the rings as served, 1.12 m off the lidar and the road. Not re-run. DRCOG's own height and ground are attributes and do
  not depend on it.
- The "By distance from the lap" table at the top, for the same reason.
- PLAYBOX's FIRST roof audit (below). It has been reissued on the native rings; the reissue is what counts.

### Heights, re-read from the table (not re-measured)

`drcog.table.json` carries the 2020 lidar reading beside every DRCOG height. The pilot block (Colfax north side, Grant to
Sherman) and five towers:

| Polygon | Building | DRCOG 2024 (m) | Lidar 2020 p50 / p95 (m) | Roof returns | Verdict |
|---|---|---|---|---|---|
| `drcog188` | 173 | 4.57 | 4.78 / 5.24 | 204 | agree |
| `drcog189` | 173 | 11.58 | 10.90 / 11.28 | 1,467 | agree |
| `drcog190` | 173 | 16.76 | 16.56 / 17.12 | 2,709 | agree |
| `drcog103` | 96 | 22.56 | 21.07 / 22.67 | 3,250 | agree |
| `drcog1253258` | 1318288 | 178.00 | 173.73 / 177.47 | 2,642 | agree |
| `drcog8768` | 8746 | 132.89 | 103.47 / 133.15 | 8,750 | agree (p50 is 29 m low: a stepped roof inside one polygon) |
| `drcog11202` | 11017 | 112.47 | 112.50 / 117.78 | 498 | agree (p95 is 5.3 m high) |
| `drcog12365` | 12111 | 94.18 | 92.82 / 99.52 | 4,799 | agree (p95 is 5.3 m high) |
| `drcog6623` | 6659 | 218.54 | 216.96 / 218.13 | 5,762 | agree (the tallest; 281 m from the lap) |

DRCOG's ground for a building (`ground_ft`, whole feet, "the common lowest point") against the lidar's ground ring median
over the 1,082 agreeing polygons: −2.19 / −0.44 / +0.04 m at p10 / p50 / p90, as a lowest point against a median should be.

Not re-verified on this Mac: no lidar was re-read here (the numbers above are the 11-25 pass's own, **read inside the
rings as served, 1.12 m off the lidar**; the reissued audit below is the independent re-measurement inside the native
rings), and the licence line (CC BY 3.0) is the 11-25 pass's record.

### An independent roof audit (PLAYBOX Codex; reissued on the native rings, 2026-12-03)

PLAYBOX Codex measured this plan on the PC against the FULL `CO_DRCOG_2_2020` lidar (4.72 M points; this Mac holds only
the ±60 m corridor): per polygon, heights over a local ground ring, a plane fit for the roof form, and an edge-rim test.

- **The first run** (bridge request 45; `roof-levels.csv` sha256 `9d830940e8378afdaf52fd8d10bf56f30754c4433bcd571aa2b7a6cd71f956f5`)
  sampled the lidar inside the rings as served, 1.12 m off. **Superseded.**
- **The reissue** (bridge note 98, continuity 2504) is the same audit inside the native rings, with the same thresholds
  and the same 874 polygons: `roof-levels.csv` sha256 `d8e4af89a616b4c1cf21a6e4bc6a79cc4c068fe1dc3689d1b3f6a525aa50eb83`,
  `roof-review-list.csv` sha256 `aa3df858e699454ac0f854b62e7069b15de22f8080496e6810cb5e46ad86dbe2`, and
  `native-changes.csv` (every old and new row) sha256 `b9bbd3c71609207ee2ce362cc76f22136de0b5ca379b51eebe9516d8131c4f0f`.
  **93 height verdicts, 75 roof forms and 180 rim readings changed.** The rim test, made at the edge, moved most.

Its tables are not in this repository (another agent's work). Scope: 874 roof-level polygons in 212 buildings: every roof
of the lap-fronting buildings, plus everything not held within 60 m of the lap.

| | Reissued | First run |
|---|---|---|
| Height agrees (p95 within the larger of 2.5 m and 12 %) | 693 | 636 |
| Lidar high | 53 | 124 |
| Lidar low | 63 | 47 |
| No corresponding roof in 2020 | 29 | 28 |
| Not covered (too few points or too little support) | 36 | 39 |
| **Carrying a height, form or source hold** (its `roof-review-list.csv`) | **319** | 397 |

| Roof form, by plane fit | Reissued | First run | | Edge rim | Reissued | First run |
|---|---|---|---|---|---|---|
| flat / low-slope (under 5°) | 650 | 606 | | no continuous rim resolved | 443 | 466 |
| mixed / unresolved | 95 | 126 | | uncertain | 287 | 317 |
| unresolved | 67 | 67 | | partial / uncertain | 122 | 84 |
| pitched | 40 | 43 | | **supported raised rim** | **22** | 7 |
| multi-facet pitched | 22 | 32 | | | | |

What that means for standing these buildings (the reissue's numbers):
- **No default parapet anywhere.** 22 polygons have a measured raised rim (0.20–0.87 m). The planner's 0.7 m parapet on
  1,669 commercial polygons has no measurement behind it.
- **A roof is flat only where it was measured flat.** 224 audited polygons are not: pitched, multi-facet, mixed or unresolved.
  For a pitched roof DRCOG's height is the highest point, so a flat top there stands the walls too tall.
- **Against the 2,203 planned rows:** 863 are in the audit (its other 11 are held polygons with no row here). Of those,
  308 carry a hold and need a look before they stand; 555 agree with no hold, 515 of them measured flat. 36 of those 515
  have a hole in the source, which a measured block holds for its own reason. The other 1,340 planned rows have no audit
  at all. (First run: 386 held, 477 agree with no hold, 439 of them flat.)
- The audit's heights are over a local ground ring (class-2 median, 1–15 m outside), not DRCOG's common lowest ground.
  The ring's own spread (p90 − p10) is 0.63 m at the median and over 2 m on 83 polygons: on sloping ground, read the spread
  before comparing a height.

**Holes: they come with the native rings.** The buildings-cache schema keeps a polygon's outer ring, so the 11-25 cache
lost every inner ring: a podium's cutout where its tower stands, a courtyard, a light well. They are data in
`drcog.cache.json`: a row with holes has `"holes"`, a list of rings, in the track frame like its outer ring.

- **Whose they are.** DRCOG Building Roofprints 2024 (CC BY 3.0), from PLAYBOX Codex's native fetch
  (`drcog.native.provenance.json`). They were first carried on 2026-12-03 from PLAYBOX's earlier restoration by OBJECTID
  (bridge request 70; `source-hole-geometries.geojson`, sha256 `94cd49b736e0459906e36a0d6b0658a667f27583a1a56ae51ed7118ad6166d45`),
  which was as served: those are the holes in `drcog.cache.served.json`, written by `carry_holes.py` and recorded in
  `drcog.holes.provenance.json`. The two fetches agree: the cross-check above covers every hole vertex.
- **How many.** 197 holes in 152 cache rows, 47,553 m² of void in the track's projection. The whole source has 213 holes in
  156 polygons; the other 4 polygons are held ones with no cache row. 94 of the 152 are outside the roof audit's 874
  polygons, so screening by the audit alone would miss them.
- **What reads them.** `check_against_road.py` cuts them out of the polygon it judges; the road reaches into no hole on
  either lap. The planner does not read them. A measured block (`tools/measured_massing.py`, the pilot's PR) HOLDS a
  polygon with a hole: the author stands an outer ring only, so it would roof the hole over. It stands only with a named
  reason, for example a cutout that a tower's own row fills.
- None of the pilot block's four roofprints has a hole.

### Reproduced

- `plan_denver.py` run on main (`d9666378`) from the as-served cache and the 2023-09-25 NAIP crop wrote a file identical to
  the carried 11-25 `source/bespoke/buildings.json` (2,203 rows; 3 left out as under 4 m²). That was the check that the
  carry lost nothing.
- 2026-12-03: `native_roofprints.py <track> <delivery> --check` reproduces `drcog.cache.json` from PLAYBOX's delivery byte
  for byte; `plan_denver.py` from that cache and the same NAIP crop writes the `buildings.json` here; and
  `check_against_road.py` writes the `road_check.json` here.
- `tests/tools/test_denver_buildings_frame.py` (13), `test_plan_buildings.py`, `test_house_gate.py` and
  `test_circuit_buildings.py` pass (53 tests).

## The pilot block as measured massing (2026-12-02; native rings and the reissued audit 2026-12-03)

Colfax's north side from Grant St to Sherman St, beside the grid: buildings 173 (roofprints 188, 189, 190) and 96
(roofprint 103). The block DECLARES those two buildings in `track.config.json` (`scenery.bespoke.blocks[0].authority`) and
pins the four tables its rows come from by sha256: `drcog.table.json`, `source/bespoke/buildings.json`, `drcog.cache.json`
(the native rings, with the holes and each row's `frame`) and `roof_audit.pilot.json`. `tools/measured_massing.py` derives the rows from them, joined on roofprint key
and Building_ID: every roofprint of both buildings, built or held. `measured_rows.py` only writes that set to
`source/bespoke/buildings.pilot.json`, with `measured_notes.json`'s readings as each row's `_note`:

`python tracks/denver-grand-prix/source/buildings/measured_rows.py tracks/denver-grand-prix`

The author and the gate derive the same rows from the same pinned tables and refuse a rows file that differs in any id,
footprint, frame, hole, height, ground, hold or source line, lacks a roofprint of a declared building, or has one twice. A
table changes only together with its pin.

**Every row says what frame its footprint is in**, in the cache's own words: `"frame": {"served_as": "track-frame", "how":
"DRCOG native EPSG:6428, no datum shift (drcog.native.provenance.json)"}`. A row with no frame, or one from DRCOG's map
service with no correction recorded, is refused by the author and by the gate. The first builds of this block (2026-12-02)
stood on the rings as served: every wall was 0.866 m west and 0.713 m north of where it stands now.

`roof_audit.pilot.json` is four rows of **PLAYBOX Codex's** roof audit as REISSUED inside the native rings (bridge note 98;
the full table's sha256 is `d8e4af89…`, in the file), copied here because the rows are built from them; the file says whose
it is. It is not this folder's measurement. For these four polygons no height verdict, roof form or rim reading changed
from the first run; the numbers below are the reissue's.

A row carries the footprint, DRCOG's height, DRCOG's ground for the building, the roof's colour class, the roof form the
audit MEASURED with its plane and rim numbers, a `source` line, and a `hold` where there is a reason not to stand it. It
carries nothing the planner invents. `track.config.json` `scenery.bespoke.blocks` stands the file with `"measured": true`
(`tools/measured_massing.py`): a row measured flat and not held stands as one flat roof at ground + height, walls to the
built ground, the neutral plain concrete. A held row is not stood unless the config accepts its hold by name with a reason.
`tools/building_gate.py` compares what was built with these rows.

| Roofprint | Building | Audit: height | Audit: roof form | Audit: edge rim | Hold | Built |
|---|---|---|---|---|---|---|
| `drcog188` | 173 | agree (p95 5.24 m, DRCOG 4.57) | flat/low-slope, 2.9° | no continuous rim (1 of 9 sectors raised) | none | yes, flat at 4.57 m |
| `drcog189` | 173 | agree (11.29 / 11.58) | flat/low-slope, 1.3° | no continuous rim (1 of 11) | none | yes, flat at 11.58 m |
| `drcog190` | 173 | agree (17.13 / 16.76) | flat/low-slope, 1.5° | no continuous rim (1 of 12) | none | yes, flat at 16.76 m |
| `drcog103` | 96 | agree (22.64 / 22.56) | **mixed/unresolved**: no plane holds it (the two largest, at 1.3° and 5.2°, hold 18.5 % and 17.6 % of the samples) | uncertain | **roof form unresolved** | **no** |

- **Building 173** is flat because it was measured flat, and has no parapet because no rim was measured. The 2022 aerial
  shows membrane roofs behind low parapets with a pediment over each wing's street front; the audit does not resolve a
  continuous rim, so none is built.
- **Building 96** is left out. The audit and the 2022 aerial agree it is not flat (a hipped clay-tile roof). DRCOG's 22.56 m
  is its highest point; the roof's returns run from 19.75 m (p10) to 22.64 m (p95). A flat top would stand 2.8 m above the
  roof's lower returns. Its measured form is not fitted yet; when it is, the row can stand in that form. The config accepts
  no reason to stand it flat meanwhile.
- The audit's ground is a ring's median (1608.3–1608.6 m for building 173, spread up to 1.3 m between p10 and p90); the rows
  stand on DRCOG's common lowest ground (1608.12 m), 0.2–0.5 m lower. The built roofs are therefore that much lower than a
  roof stood on the audit's datum would be; both are inside the audit's own agreement. As absolute elevations, the built
  roofs against the lidar's median roof surface (the reissued audit's ground ring + p50) are −0.41 m (`drcog188`), +0.16 m
  (`drcog189`) and −0.27 m (`drcog190`). PLAYBOX Codex's Windows review of the first build (receipt continuity 2434) read
  −0.395, +0.220 and −0.252 m from the first audit and kept the datum: DRCOG's stereo height and DRCOG's common lowest
  ground are one source observation, so the pair belongs together; the same height over the lidar ring's median would mix
  two datums.
- The textures are named by the track, not left to the engine's asset set: walls and collider (rows `BUILDING_TILTUP`,
  `1WALL_TILTUP`) bind `concrete_plain_diffuse.jpg` with `concrete_plain_normal.jpg`; the roof (row `ROOFTOP_TAN`) binds
  `roof_tan_diffuse.jpg`. All three are in `texture_overrides` and in `ship.json` `sync_in.assets`. A build without one of
  them stops (the sync, the author's refusal, or the `textures` gate); it does not fall back on another texture.
- **The collider and the walls are checked where a car is.** At every sample of each outline the gate cuts the built
  collider and the built wall at 0.50 m and 1.20 m over the built ground under that sample. This block: 131 of 131, 345 of
  345 and 390 of 390 samples at both heights, collider and walls. (A collider whose lower vertices had been raised 2.8 m
  off the ground passed the gate before this: PLAYBOX Codex's fifth control.) And no opening: walked every 0.025 m, the
  longest run of outline where a collider or a wall is missing at those heights is 0.0 m on all three; the gate allows
  0.10 m. (A 2.60 m opening in one face of `drcog190`'s collider passed on the share alone: its sixth control.)
- **The gate cannot see registration; the frame check is what it can do.** It compares the build with the rows, and both
  carry the same lon/lat, so the first builds passed it with every wall 1.12 m off the road. The rings are native now
  ("The frame" above), the rows say so, and the cross-check that they are where they should be is the plan's
  (`check_registration.py`), not the gate's.
- The roof colour class is one of three (white, tan, dark).
- None of the four roofprints has a hole in the source.
- Facades, parapets, cornices, pediments and the ground between kerb and wall are not built.

## The whole-confirmed buildings round the lap (2026-12-03)

A building is **whole-confirmed** when every roofprint `drcog.table.json` gives it reads `flat: confirmed by both` in
`roof_forms.compare.json`: the lidar roof fit and PLAYBOX Codex's reissued roof audit both measured it flat, its height
agrees, and nothing holds it. The committed tables give forty. One is the pilot's building 173. Of the other thirty-nine,
**29 stand** as measured massing and **10 do not**, each for a reason written in `confirmed.declared.json`. Nothing is
decided in code: `confirmed_groups.py` only checks that list against the pinned tables and writes what follows from it.

```
python tracks/denver-grand-prix/source/buildings/confirmed_groups.py tracks/denver-grand-prix check
python tracks/denver-grand-prix/source/buildings/confirmed_groups.py tracks/denver-grand-prix audit <PLAYBOX's roof-levels.csv>
python tracks/denver-grand-prix/source/buildings/confirmed_groups.py tracks/denver-grand-prix rows
python tracks/denver-grand-prix/source/buildings/confirmed_groups.py tracks/denver-grand-prix config
```

The mechanism is the pilot's, unchanged: one `"measured": true` group per block in `track.config.json`
`scenery.bespoke.blocks` (22 groups, `source/bespoke/buildings.confirmed.<id>.json`, 68 rows), each declaring its buildings
and pinning the same tables by sha256, with `roof_audit.confirmed.json` as its audit table: PLAYBOX Codex's own 68 rows,
copied from its reissued `roof-levels.csv` (sha256 `d8e4af89…`) with the pilot table's field types. It is that agent's
measurement, not this folder's, and the file says so. `tests/tools/test_denver_confirmed_buildings.py` holds the committed
files to all of this.

| Group | Where | Building | Roofprints | Heights, m | Footprint, m² | Nearest wall to the lap ribbon, m |
|---|---|---|---|---|---|---|
| `b01` | East Colfax Avenue, Colfax Avenue to Grant Street | 57 | 1 | 16.76 | 1,328 | 3.0 |
| `b01` | East Colfax Avenue, Colfax Avenue to Grant Street | 334589 | 1 | 11.28 | 1,031 | 2.5 |
| `b08` | West Colfax Avenue, 14th Street to Court Place | 1420 | 1 | 11.89 | 644 | 101.0 |
| `b09` | West Colfax Avenue, Court Place to Tremont Place | 334070 | 1 | 2.74 | 69 | 41.9 |
| `b10` | West Colfax Avenue, Tremont Place to 12th Street / Glenarm Place | 36 | 1 | 4.88 | 296 | 6.5 |
| `b12` | West Colfax Avenue, Galapago Street / Welton Street to Speer Boulevard | 334536 | 1 | 5.49 | 1,053 | 7.8 |
| `b12` | West Colfax Avenue, Galapago Street / Welton Street to Speer Boulevard | 334554 | 1 | 8.23 | 446 | 15.4 |
| `b13` | North Speer Boulevard, Speer Boulevard to Stout Street | 334188 | 1 | 13.72 | 844 | 24.4 |
| `b15` | Stout Street, 14th Street to 15th Street | 7388 | 4 | 64.62 to 66.75 | 2,339 | 4.7 |
| `b16` | 15th Street, 15th Street to Champa Street | 9066 | 1 | 8.53 | 576 | 2.6 |
| `b17` | 15th Street, Champa Street to Curtis Street | 10182 | 1 | 9.75 | 306 | 2.9 |
| `b20` | 15th Street, Lawrence Street to Larimer Street | 12608 | 8 | 12.50 to 28.96 | 2,051 | 3.2 |
| `b22` | 15th Street, Market Street to Blake Street | 15947 | 5 | 5.18 to 14.33 | 1,968 | 4.8 |
| `b24` | Blake Street, 14th Street to Auraria Parkway / Speer Boulevard | 12124 | 5 | 11.28 to 21.64 | 3,761 | 7.7 |
| `b24` | Blake Street, 14th Street to Auraria Parkway / Speer Boulevard | 13307 | 1 | 7.62 | 548 | 12.8 |
| `b25` | North Speer Boulevard, Auraria Parkway / Speer Boulevard to Auraria Parkway | 12389 | 3 | 12.19 to 24.69 | 3,916 | 65.7 |
| `b30` | North Speer Boulevard, Saint Francis Way to Champa Street / Kalamath Street | 2077 | 4 | 5.49 to 14.33 | 6,366 | 28.4 |
| `b31` | North Kalamath Street, Champa Street / Kalamath Street to Colfax Avenue | 1112 | 2 | 5.49 to 9.75 | 5,514 | 122.0 |
| `b32` | North Kalamath Street, Colfax Avenue to 14th Avenue | 331573 | 1 | 7.62 | 544 | 5.4 |
| `b32` | North Kalamath Street, Colfax Avenue to 14th Avenue | 332428 | 1 | 5.79 | 408 | 13.9 |
| `b33` | West 14th Avenue, 14th Avenue to Santa Fe Drive | 330856 | 1 | 7.62 | 391 | 17.9 |
| `b37` | North Speer Boulevard, Colfax Avenue to 14th Avenue | 330381 | 1 | 5.18 | 236 | 39.9 |
| `b38` | West 14th Avenue, 14th Avenue to Speer Boulevard | 331806 | 1 | 3.96 | 88 | 12.6 |
| `b44` | West 14th Avenue, Cherokee Street to Bannock Street | 328189 | 1 | 5.79 | 431 | 92.7 |
| `b44` | West 14th Avenue, Cherokee Street to Bannock Street | 330862 | 2 | 12.80 to 16.15 | 2,014 | 6.6 |
| `b44` | West 14th Avenue, Cherokee Street to Bannock Street | 330896 | 2 | 32.61 to 38.10 | 410 | 4.0 |
| `b45` | West 14th Avenue Parkway, Bannock Street to Broadway | 329802 | 14 | 8.84 to 41.76 | 6,931 | 14.1 |
| `near` | within 60 m of the lap, not on the scoping pass's fronting list | 14084 | 1 | 9.75 | 405 | 29.7 |
| `near` | within 60 m of the lap, not on the scoping pass's fronting list | 334601 | 1 | 11.89 | 600 | 48.7 |

Footprint is the sum of the building's roofprints. Distance is from the nearest roofprint edge to the edge of the lap's
built road ribbon on this base (main's road).

**Not stood, of the forty:**

| Building | Roofprints | Tallest, m | Footprint, m² | Nearest wall to the lap ribbon, m | Why it does not stand |
|---|---|---|---|---|---|
| 9 | 1 | 5.79 | 643 | -0.1 | roofprint `drcog8` overlaps the built road: 0.13 m into this base's lap ribbon (PLAYBOX Codex measured 1.08 m² on the exported road), and still 0.15 m on PR #75's road |
| 131 | 1 | 13.41 | 1,529 | 1.7 | the lidar puts 86 % of roofprint `drcog143` at 8.89 m; DRCOG's 13.41 m is reached only by the returns' 95th percentile (13.18 m). Flat at 13.41 m it would be 4.5 m too tall over most of its footprint |
| 330 | 2 | 10.06 | 888 | 26.0 | roofprint `drcog374` has an unfilled 7.4 m² hole; the author cannot build a hole |
| 7458 | 5 | 72.24 | 2,294 | 46.4 | the lidar puts 82 % of roofprint `drcog7434` at 13.61 m and 17 % at 16.04 m; DRCOG's height is 16.76 m: 3.1 m over most of that roof |
| 8651 | 3 | 25.30 | 1,610 | 3.0 | the lidar puts 78 % of roofprint `drcog8668` at 21.34 m and 20 % at 23.63 m; DRCOG's height is 25.30 m: 3.9 m over most of that roof |
| 12359 | 4 | 19.20 | 3,607 | 58.6 | the house-seat gate reads its tower `drcog12632` as sunken (base 1.01 m under the built ground, limit 1.0 m): DRCOG's ground figure for the building is 0.86 to 1.19 m under the built and lidar ground there |
| 12535 | 1 | 5.18 | 128 | 72.9 | the house-seat gate reads it as sunken (base 1.33 m under the built ground, limit 1.0 m): DRCOG's ground figure is 1.18 to 1.40 m under the built and lidar ground |
| 330857 | 5 | 26.21 | 8,675 | 4.5 | roofprint `drcog319783` (26.21 m) has two holes, 606 and 339 m², filled by LOWER roofs (9.45 m): courts, which a roofed-over outer ring would bury |
| 330860 | 1 | 4.27 | 310 | 5.8 | roofprint `drcog319786` has the plan roof class 'shingle', which the massing does not bind (white, tan, dark only) |
| 334592 | 1 | 8.53 | 846 | 5.5 | roofprint `drcog323409` has a measured raised rim of 0.36 m (8 of 12 sectors); flat at 8.53 m would put its roof deck about 0.33 m too high |

- **Two rows stand on an accepted hole** (`accept_holds` in their groups): `drcog1147` (building 1112, hole 347.4 m²) and
  `drcog319788` (building 330862, hole 278.5 m²). In both the hole is the cutout where a TALLER roofprint of the same
  building stands (`drcog1148` at 9.75 m over 5.49 m; `drcog319789` at 16.15 m over 12.80 m) and that roofprint fills it
  completely, so the outer ring stood at the lower height lies wholly inside the taller block and roofs nothing real over.
  A hole that a LOWER roof fills is a court and is not accepted (building 330857); an unfilled hole is not accepted
  (building 330). A test checks that every accepted hole names a taller roofprint of its own building.
- **The audit's height agreement is its 95th percentile's, so the median is checked too.** The audit calls a height
  "agree" when the roof returns' 95th percentile is within 2.5 m (or 12 %) of DRCOG's stereo height. A roof whose top few
  percent reach that height agrees even where the flat deck is metres lower. The first build of this branch stood building
  131 that way: 86 % of its roof is one level at 8.89 m and the block stood at DRCOG's 13.41 m, 4.5 m too tall over most
  of 1,528 m², 1.7 m from the lap. `confirmed_groups.py check` now refuses a declared building with any roofprint whose
  MEDIAN lidar roof is outside the audit's own margin of the height it would stand at, which leaves buildings 131, 7458
  and 8651 out. Nothing else changes: the rule and the audit are as they were. Among the 68 rows that stand, the audit's
  median height over its ground ring is within 1.0 m of DRCOG's height on 50 and within 0.5 m on 33; as an absolute
  elevation (ring ground + median against DRCOG's ground + height, which is what the build stands) it is within 1.0 m on
  62 and within 0.5 m on 60. The largest differences are two towers of building 7388 (the deck 2.9 and 3.1 m under tops
  of 64.62 and 64.92 m, inside 12 %), `drcog60` of building 57 (the whole roof reads 15.0 m, its 95th percentile 15.18 m,
  and DRCOG has 16.76 m), `drcog319288` (3.67 m against 5.18 m) and `drcog36` (3.53 m against 4.88 m). Whether the higher
  line on those is a parapet at the street wall cannot be read from the tables. Across all 444 confirmed roofprints, 24 in 19 buildings have
  a median outside the margin.
- **DRCOG's ground figure is one number per building, and it is the low one.** Every row stands its roof at DRCOG's ground
  for the building plus DRCOG's height (see the pilot's note on the datum above). Over the rows stood in the first build of
  this branch, the built ground under the walls is 0.16 m above that figure at the median and up to 1.47 m above it, and
  the 2020 lidar's own ground ring agrees with the built ground (median difference 0.04 m). The ROOFS are where the lidar
  has them: the lidar's median roof surface as an absolute elevation is within 0.5 m of the built roof on 70 of those 85
  rows and within 1.0 m on 75. So where the two disagree it is the building's visible height over the real ground that is
  less than DRCOG's height figure, not the roof that is misplaced. The walls run down to the source's ground, and the
  house-seat gate reads a base more than 1.0 m under the lowest ground beneath an island as sunken: that is what leaves
  buildings 12359 and 12535 out. Building 329802's figure is more than 1.0 m under the built ground at 9 of its fourteen
  roofprints as well (up to 1.47 m), but its site falls 1.4 m across the building (built ground 17.96 to 19.35 m
  under its walls) and the figure is its low corner: the gate judges an island by the lowest ground under its whole ring,
  finds the base 0.35 m under it, and passes. Of the buildings stood, the nearest to the line is 2077 (0.77 m against
  1.0). Neither the gate nor the placement rule is changed here.
- **Colliders.** A row within 60 m of the lap carries a collider; the gate requires one within 50 m. The terrain under
  these buildings is the 10 m grid, whose triangles reach 14.2 m on an edge, so each group declares the pilot's
  `collider_tri_m` 14.5. Rows past 60 m (all of buildings 1112, 1420, 12389 and 328189, and the far roofprints of 2077
  and 329802: 17 of the 68 rows) stand as walls and roof with no collider.
- **Roof colour classes** white, tan and dark are bound (`ROOFTOP_WHITE`, `ROOFTOP_TAN`, `ROOFTOP_DARK` in
  `texture_overrides` and `ship.json`). The plan's fourth class, shingle, is not, which leaves building 330860 out.
- **What is not here:** facades, parapets and rooftop plant, the ground between kerb and wall, any pitched or stepped
  roof, and every building that is not whole-confirmed (the other 172 of the audit's 212, and everything the audit did not
  reach). The walls are one neutral plain concrete.
