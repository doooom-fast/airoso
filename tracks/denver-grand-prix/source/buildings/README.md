# Denver GP downtown buildings, pass 1 (measured footprints and heights)

By claude-dgp-data (Claude Opus 5.5, Mac), 2026-11-25. Kevin asked for "as many of the downtown buildings modeled as possible".

- Branch: `claude/dgp-downtown-buildings`, local only, on Drive 2 `9795c929`.
- Scope: this is a **plan** pass. It produced `source/bespoke/buildings.json`, the file that `tools/author_bespoke_blend.py` "blocks" stands. Nothing has been stood in Blender, exported, gated or installed; that is Codex's lane.

## Result

**903 buildings (2,203 roof-level polygons) are planned.** Every height is measured: `heights by source {'height': 2203}`, none invented. The tallest is 218.5 m (714 ft, Republic Plaza).

| Class (planner) | Polygons | Height p50 | Max | Form and skin (by class, `[invented]` in `tools/plan_buildings.py`) |
|---|---|---|---|---|
| commercial | 1,669 | 18.3 m | 218.5 m | flat roof with parapet, tilt-up |
| shed (DRCOG Garage/Shed, small Misc) | 261 | 3.1 m | 7.6 m | low gable, metal |
| house (Residential under 350 m² and under 12 m) | 178 | 5.5 m | 9.5 m | hip, siding |
| apartments (other Residential) | 62 | 9.6 m | 46.6 m | flat roof with parapet, stucco |
| industrial (DRCOG Parking Structure) | 33 | 17.7 m | 49.1 m | flat, tilt-up |

**Roof colour class.** Read off the 2023-09-25 NAIP: dark 906, tan 769, white 350, shingle 178.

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
python tracks/denver-grand-prix/source/buildings/plan_denver.py tracks/denver-grand-prix source/buildings/plan.json
python -I tracks/denver-grand-prix/source/buildings/preview_buildings.py tracks/denver-grand-prix source/buildings/plan.json <out>
```

Use the lidar venv (laspy, lazrs, pyproj, scipy). The road triangles are the ones the furniture-boundary audit uses.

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

| | main (0.2.0) | PR #71 |
|---|---|---|
| Lap points | 2,184 | 2,185 |
| Polygons touching or overlapping the lap ribbon | 5 | 4 |
| On a side-street stub only | 0 | 0 |
| Within 3 m of the ribbon | 34 | 34 |
| Within 60 m | 513 | 513 |

- **The ones that touch**, by how far they reach into the ribbon: `drcog13631` (building 13256, 64.3 m tall) 0.33 m;
  `drcog10811` (building 10643, 3.7 m) 0.19 m; `drcog15684` (building 15226, 7.6 m) 0.07 m; `drcog11192` (building 11017,
  9.1 m) 0.01 m; and on main only `drcog13964` (building 13548, 8.2 m) 0.01 m, which PR #71's kerb clears by 2.9 m. At
  these sizes it is the ribbon's width against a roofprint drawn at the eave, not a building in the street, but the author
  refuses a footprint on the paved: each needs a look before it stands.
- **46 polygons moved by more than 0.5 m** between the two, all further from the road on PR #71: building 13548 by
  1.2–3.1 m (17 polygons, beside the Kalamath branch, whose west kerb came in), building 14352 by 0.9–1.9 m (15),
  building 16059 by 1.6–3.0 m (4, at 142–149 m) and smaller groups. The pilot block is among them: `drcog190`
  3.81 -> 5.06 m and `drcog103` 9.23 -> 10.16 m (area 1's north kerb). The full list is in `road_check.json`.
- The held list (`drcog.held.json`) was not re-derived: the five Convention Center polygons over the road have no geometry in
  the cache, so this check cannot see them. They stay held.
- **A projection difference in the 11-25 pass's own numbers.** `drcog_buildings.py` and `preview_buildings.py` turn lon/lat
  into metres with a two-term series; the build uses `scripts.geometry.projection`'s. The two differ by 0.87 m in east at the
  lap's west end (1,637 m from the origin) and 0.15 m at its east end. So the table's `lap_distance_m` and `on_road_m2`, and
  the held test built on them, are off by up to that much far from the origin. The footprints themselves are lon/lat and
  are not affected; this check uses the build's series.

### Not verified: where the roofprints sit in the road's frame (2026-12-03)

The roofprints reached this plan as WGS84 lon/lat from DRCOG's map service (the 11-25 extract) and go to the track frame
through the build's projection. PLAYBOX Codex has found (bridge note 84) that DRCOG 2024 data taken from that service as
lon/lat and converted locally lands **−0.869 m east and +0.713 m north (1.12 m)** of its native EPSG:6428 position. Whether
this plan's roofprints carry that offset against the road and the lidar is being tested in two other lanes: a fit of the
footprints to the lidar's roof outlines, and an audit of every conversion path. It is not settled, and nothing here is
shifted.

Until it is, every sub-metre distance of the road check above depends on it: the five polygons that touch the ribbon (by
0.01–0.33 m) and the 34 within 3 m. A move of that size would change which of them touch. So "it is the ribbon's width
against a roofprint drawn at the eave" is one reading of the five contacts; the roofprints' registration is another.
A distance between two things of the same DRCOG source (a roofprint to DRCOG's own edge of pavement, a hole inside its
roofprint) does not depend on it.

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

Not re-verified on this Mac: no lidar was re-read here on 2026-12-02 (the numbers above are the 11-25 pass's own; the
audit below is the independent re-measurement), the roofprint extract was not re-hashed against DRCOG here, and the
licence line (CC BY 3.0) is the 11-25 pass's record.

### An independent roof audit (PLAYBOX Codex, 2026-12-02)

After this plan was carried, PLAYBOX Codex re-measured it on the PC against the FULL `CO_DRCOG_2_2020` lidar (234 EPT
nodes, 66.2 MB, 4.72 M points; this Mac holds only the ±60 m corridor) and DRCOG's original 2024 polygons fetched by
OBJECTID with their holes. Bridge request 45; receipt `playbox.windows_roof_audit_20261202` on codex-continuity. Its tables
are not in this repository (another agent's work, and 301 kB): `roof-levels.csv`, sha256
`9d830940e8378afdaf52fd8d10bf56f30754c4433bcd571aa2b7a6cd71f956f5`; `receipt.json`, sha256
`ce84b248816ce7c9a72a6b89b5fda0aca0070a8130ea218acb2f88e7854a98cf`. It pinned this plan at `d2da1eab` and checked each
polygon's building id, height and outer ring against `drcog.cache.json`.

Scope: 874 roof-level polygons in 212 buildings: every roof of the 157 lap-fronting buildings, plus everything not held
within 60 m of the lap.

| | Polygons |
|---|---|
| Height agrees (p95 within the larger of 2.5 m and 12 %) | 636 |
| Lidar high | 124 |
| Lidar low | 47 |
| No corresponding roof in 2020 | 28 |
| Not covered (too few points or too little support) | 39 |
| **Carrying a height, form or source hold** (its `roof-review-list.csv`) | **397** |

| Roof form, by plane fit | Polygons | | Edge rim | Polygons |
|---|---|---|---|---|
| flat / low-slope (under 5°) | 606 | | no continuous rim resolved | 466 |
| mixed / unresolved | 126 | | uncertain | 317 |
| unresolved | 67 | | partial / uncertain | 84 |
| pitched | 43 | | **supported raised rim** | **7** |
| multi-facet pitched | 32 | | | |

What that means for standing these buildings:
- **No default parapet anywhere.** Seven polygons have a measured raised rim (0.25–0.46 m). The planner's 0.7 m parapet on
  1,669 commercial polygons has no measurement behind it.
- **A roof is flat only where it was measured flat.** 268 audited polygons are not: pitched, multi-facet, mixed or unresolved.
  For a pitched roof DRCOG's height is the highest point, so a flat top there stands the walls too tall.
- **Against the 2,203 planned rows:** 863 are in the audit (its other 11 are held polygons with no row here). Of those,
  386 carry a hold and need a look before they stand; 477 agree with no hold, 439 of them measured flat. The other 1,340
  planned rows have no audit at all.
- The audit's heights are over a local ground ring (class-2 median, 1–15 m outside), not DRCOG's common lowest ground.
  The ring's own spread (p90 − p10) is 0.63 m at the median and over 2 m on 83 polygons: on sloping ground, read the spread
  before comparing a height.

**Holes: carried on 2026-12-03.** The buildings-cache schema keeps a polygon's outer ring, so the 11-25 cache lost every
inner ring: a podium's cutout where its tower stands, a courtyard, a light well. They are back as data, in
`drcog.cache.json` itself: a row with holes has `"holes"`, a list of rings.

- **Whose they are.** DRCOG Building Roofprints 2024 (CC BY 3.0). PLAYBOX Codex restored them from DRCOG's feature service
  by OBJECTID (bridge request 70, receipt continuity 2434); its `source-hole-geometries.geojson` has sha256
  `94cd49b736e0459906e36a0d6b0658a667f27583a1a56ae51ed7118ad6166d45`. `drcog.holes.provenance.json` records that, and
  `carry_holes.py` is how they were written in.
- **How many.** 197 holes in 152 cache rows, 47,553 m² of void in the track's projection. The whole source has 213 holes in
  156 polygons (PLAYBOX: about 51,486 m² in UTM 13N); the other 4 polygons are held ones with no cache row. 94 of the 152
  are outside the roof audit's 874 polygons, so screening by the audit alone would miss them.
- **Checked here.** Each OBJECTID is a cache row of the same Building_ID; each restored exterior is the cache's outer ring
  (least IoU 0.9991); each hole lies inside it. Against the second copy of the source on this Mac (Codex's 11-25 extract),
  all 152 agree in ring count and in every hole's area within 0.05 m².
- **Nothing else moved.** No row changes apart from the new key, and `plan_denver.py` still writes the same
  `buildings.json` (the planner does not read holes).
- **What reads them.** `check_against_road.py` cuts them out of the polygon it judges; the road reaches into no hole on
  either lap. A measured block (`tools/measured_massing.py`, the pilot's PR) HOLDS a polygon with a hole: the author
  stands an outer ring only, so it would roof the hole over. It stands only with a named reason, for example a cutout
  that a tower's own row fills.
- None of the pilot block's four roofprints has a hole.

### Reproduced on main

`plan_denver.py` run on main (`d9666378`) from `drcog.cache.json` and the 2023-09-25 NAIP crop writes a file identical to the
carried `source/bespoke/buildings.json` (2,203 rows; 3 left out as under 4 m²). `tests/tools/test_plan_buildings.py`,
`test_house_gate.py` and `test_circuit_buildings.py` pass (40 tests).

## The pilot block as measured massing (2026-12-02)

Colfax's north side from Grant St to Sherman St, beside the grid: buildings 173 (roofprints 188, 189, 190) and 96
(roofprint 103). The block DECLARES those two buildings in `track.config.json` (`scenery.bespoke.blocks[0].authority`) and
pins the four tables its rows come from by sha256: `drcog.table.json`, `source/bespoke/buildings.json`, `drcog.cache.json`
(with the holes) and `roof_audit.pilot.json`. `tools/measured_massing.py` derives the rows from them, joined on roofprint key
and Building_ID: every roofprint of both buildings, built or held. `measured_rows.py` only writes that set to
`source/bespoke/buildings.pilot.json`, with `measured_notes.json`'s readings as each row's `_note`:

`python tracks/denver-grand-prix/source/buildings/measured_rows.py tracks/denver-grand-prix`

The author and the gate derive the same rows from the same pinned tables and refuse a rows file that differs in any id,
footprint, hole, height, ground, hold or source line, lacks a roofprint of a declared building, or has one twice. A table
changes only together with its pin.

`roof_audit.pilot.json` is four rows of **PLAYBOX Codex's** roof audit (bridge request 45), copied here because the rows are
built from them; the file says whose it is and gives the full table's sha256. It is not this folder's measurement.

A row carries the footprint, DRCOG's height, DRCOG's ground for the building, the roof's colour class, the roof form the
audit MEASURED with its plane and rim numbers, a `source` line, and a `hold` where there is a reason not to stand it. It
carries nothing the planner invents. `track.config.json` `scenery.bespoke.blocks` stands the file with `"measured": true`
(`tools/measured_massing.py`): a row measured flat and not held stands as one flat roof at ground + height, walls to the
built ground, the neutral plain concrete. A held row is not stood unless the config accepts its hold by name with a reason.
`tools/building_gate.py` compares what was built with these rows.

| Roofprint | Building | Audit: height | Audit: roof form | Audit: edge rim | Hold | Built |
|---|---|---|---|---|---|---|
| `drcog188` | 173 | agree (p95 5.25 m, DRCOG 4.57) | flat/low-slope, 3.2° | no continuous rim (1 of 10 sectors raised) | none | yes, flat at 4.57 m |
| `drcog189` | 173 | agree (11.29 / 11.58) | flat/low-slope, 1.4° | no continuous rim (1 of 9) | none | yes, flat at 11.58 m |
| `drcog190` | 173 | agree (17.12 / 16.76) | flat/low-slope, 1.5° | no continuous rim (2 of 11) | none | yes, flat at 16.76 m |
| `drcog103` | 96 | agree (22.67 / 22.56) | **mixed/unresolved**: planes at 25.6° and 26.4°, each under 18 % of the samples | uncertain | **roof form unresolved** | **no** |

- **Building 173** is flat because it was measured flat, and has no parapet because no rim was measured. The 2022 aerial
  shows membrane roofs behind low parapets with a pediment over each wing's street front; the audit does not resolve a
  continuous rim, so none is built.
- **Building 96** is left out. The audit and the 2022 aerial agree it is not flat (a hipped clay-tile roof). DRCOG's 22.56 m
  is its highest point; the roof's returns run from 19.70 m (p10) to 22.67 m (p95). A flat top would stand 2.9 m above the
  roof's lower returns. Its measured form is not fitted yet; when it is, the row can stand in that form. The config accepts
  no reason to stand it flat meanwhile.
- The audit's ground is a ring's median (1608.3–1608.6 m for building 173, spread up to 1.4 m between p10 and p90); the rows
  stand on DRCOG's common lowest ground (1608.12 m), 0.2–0.5 m lower. The built roofs are therefore that much lower than a
  roof stood on the audit's datum would be; both are inside the audit's own agreement. As absolute elevations, the built
  roofs against the lidar's median roof surface (the audit's ground ring + p50) are −0.39 m (`drcog188`), +0.22 m
  (`drcog189`) and −0.25 m (`drcog190`). PLAYBOX Codex's Windows review (receipt continuity 2434) read the same three
  (−0.395, +0.220, −0.252 m) and kept the datum: DRCOG's stereo height and DRCOG's common lowest ground are one source
  observation, so the pair belongs together; the same height over the lidar ring's median would mix two datums.
- The textures are named by the track, not left to the engine's asset set: walls and collider (rows `BUILDING_TILTUP`,
  `1WALL_TILTUP`) bind `concrete_plain_diffuse.jpg` with `concrete_plain_normal.jpg`; the roof (row `ROOFTOP_TAN`) binds
  `roof_tan_diffuse.jpg`. All three are in `texture_overrides` and in `ship.json` `sync_in.assets`. A build without one of
  them stops (the sync, the author's refusal, or the `textures` gate); it does not fall back on another texture.
- **Registration is not verified, and the gate cannot see it.** Where the roofprints sit in the road's frame is open (the
  section "Not verified: where the roofprints sit in the road's frame" above). The gate compares the build with the rows,
  and both carry the same lon/lat, so a block about a metre off the road still reads IoU 1.0. The three built roofprints
  may be that far from where they belong against the kerb. Nothing is shifted.
- The roof colour class is one of three (white, tan, dark).
- None of the four roofprints has a hole in the source.
- Facades, parapets, cornices, pediments and the ground between kerb and wall are not built.
