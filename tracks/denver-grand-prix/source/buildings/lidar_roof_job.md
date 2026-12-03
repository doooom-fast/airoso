# Roof forms from lidar: how roof_forms.fronting.json was made (2026-12-03)

Every step, the machine it ran on, and what it read and wrote. Nothing here was installed, and no lidar file is in the repo.

## First: where the roofprints sit, and which footprints this table was fitted on

The plan's roofprints first came from DRCOG's map service as WGS 84 lon / lat. The track's frame is NAD83(2011) lon / lat
written as WGS 84, which the lidar and the aerial share, and the as-served roofprints stood **0.866 m west and 0.713 m
north** of where they belong in it (two registration audits on 2026-12-03, the Mac's and PLAYBOX Codex's, agreeing to
4 mm). This folder's own check on the buildings agreed (a vector is the translation that moves the first onto the second,
metres east / north; medians with their quartiles):

| | East | North | On |
|---|---|---|---|
| as-served roofprint to lidar roof outline | +0.90 (0.35 to 1.30) | -1.03 (-1.45 to -0.55) | 68 flat roofs, footprint_registration.py, G10 |
| as-served roofprint to aerial edges | +0.80 (0.53 to 1.00) | -0.80 (-0.97 to -0.50) | 26 low roofs (6 to 10 m), aerial_registration.py, Mac |
| as-served roofprint to lidar, those 26 | +1.08 (0.71 to 1.29) | -1.00 (-1.41 to -0.50) | |
| lidar to aerial, those 26 | -0.18 (-0.58 to 0.10) | +0.28 (-0.29 to 0.69) | |
| **the plan's native roofprints to lidar** | 0.00 (-0.35 to 0.50) | -0.30 (-0.75 to 0.15) | 69 flat roofs, the same check, G10 |

East agrees with the audits to a few centimetres on every leg. North runs 0.1 m (aerial) to 0.3 m (lidar) more than the
audits' 0.713 m on the buildings, and the same 0.3 m is left on the native roofprints. PLAYBOX Codex's review
(2026-12-03) measured that remainder three more ways: the native rings against the original returns give -0.169 m north
over 64 buildings when a symmetric size term is fitted separately; twelve ground kerb controls give -0.323 m; and this
folder's own method replayed gives -0.329 m per roofprint or -0.250 m per building. Its conclusion, taken here: a relative
south displacement whose size depends on the edge convention and on the feature measured, and no universal translation.
**Nothing is translated.** The aerial leg does not remove relief
displacement: only roofs of 10 m or lower were read, and the lean is left in as scatter, so one building is good to about
a metre.

What the machine that ran the extract does with coordinates: pyproj 3.8.0, PROJ 9.8.1, no grid files, network off;
EPSG:4326 to EPSG:32613 and EPSG:3857 to EPSG:32613 are plain projections with no datum step.

**Three runs, and which one this table is.** The lidar tools are unchanged throughout.

1. On the as-served roofprints, at face value (1.12 m off the roofs). Superseded.
2. On a copy of them moved +0.866 m east, -0.713 m north (shift_footprints.py), while the plan was still uncorrected.
   Superseded, and kept here only as the comparison.
3. **On the plan's own footprints once they became DRCOG's native rings in the track frame** (source/bespoke/buildings.json,
   sha256 `edad4af0…9f05f023`), with no shift. roof_forms.fronting.json is this run; its "registration" block carries the
   check in the last row above.

The copy of run 2 stood within 8 mm of the native rings at every vertex of all 2,203 (the native ring is the as-served
ring moved 0.865 m east and 0.718 m south). Between runs 2 and 3, 10 of 2,203 forms differ (three poor to parts, three parts
to poor, and four singles), and where the form is the same the residual differs by 0.000 m at the median and 0.004 m at
the 95th percentile.

How much the registration matters, same tool and tile, all 2,203 planned roofs:

| | 1: as served | 2: shifted copy | 3: native (this table) |
|---|---|---|---|
| flat | 602 | 668 | 667 |
| one plane | 181 | 186 | 187 |
| gable | 24 | 89 | 88 |
| hip | 5 | 20 | 21 |
| parts | 150 | 129 | 130 |
| poor (no form holds it) | 232 | 127 | 127 |
| not measured | 1,009 | 984 | 983 |
| residual, median / p90 | 0.35 / 0.62 m | 0.26 / 0.51 m | 0.26 / 0.51 m |

Between runs 1 and 3, 326 of 2,203 forms differ.

## The steps

| Step | Machine | Command (from the repo root) | Result |
|---|---|---|---|
| The node list | Mac | (written from PLAYBOX Codex's roof-audit receipt) | `lidar_nodes.json`: 234 nodes, 66,238,425 bytes |
| Held nodes checked | Mac | SHA-256 of the 11-25 corridor fetch against the list | 176 of the 234 held, all matching; 58 missing |
| Fetch the rest | G10 | `python -I …/fetch_ept_nodes.py …/lidar_nodes.json <nodes>` | 58 fetched from the public USGS bucket (16,588,650 bytes), 0 failed; all 234 verified |
| One tile in metres | G10 | `python -I …/ept_nodes_to_tile.py …/lidar_nodes.json <nodes> source/bespoke/buildings.json <tile.laz>` | 9,951,032 points read (the audit's own count), 9,530,450 kept; EPSG:32613; peak 0.94 GB, 44 s |
| Registration, lidar | G10 | `python -I …/footprint_registration.py <tile.laz> source/bespoke/buildings.json …` | the table above (as served, and again on the native rings); 58 s |
| Registration, aerial | Mac | `python -I …/aerial_registration.py <DRAPP 2022 tiles> source/bespoke/buildings.json <lidar result> …` | the table above; peak 0.66 GB, 26 s |
| Roof points | G10 | `python -I tools/lidar_roof_forms.py extract source/bespoke/buildings.json points.npz data/centerline.local.json <tile.laz>` | 2,203 footprints, 1,795,617 roof points, 219,763 edge-band points |
| Fit | G10 | `python tools/lidar_roof_forms.py fit points.npz source/bespoke/buildings.json roof_forms.all.json` | column 3 above; extract, fit and the registration check peak 1.25 GB, 220 s |
| Pack | Mac | `python pack_roof_forms.py roof_forms.all.json points.npz <audit csv> <tile sha256> roof_forms.fronting.json --checked <registration.json>` | the 863 polygons the audit also measured |
| Compare and judge | Mac | `python roof_forms_compare.py <reissued audit csv>` | `roof_forms.compare.json` |

The G10 runs under the job runner's cap (4 GB, lowest CPU and disk priority); the tools went over as an archive of commit
34a386f3 and ran unchanged. Checksums: tile `fa0a3458…ced2062`, points `e6488e9e…27444784f`, fit output
`e9d8546d…1ed78666` (in full in roof_forms.fronting.json). The node fetch ran before fetch_ept_nodes.py took the repo's
HTTPS context; every node was checked against its SHA-256 either way.

## Why the nodes are turned into a tile first

The public Entwine nodes are in EPSG:3857. At Denver one of its units is about 0.77 m on the ground, and both lidar
tools read their horizontal thresholds in the tile's own units, so read as they are the 0.75 m inset, the ground rings
and the 1 m cover cells would each be about 23 % short. `ept_nodes_to_tile.py` projects the points to EPSG:32613 (metres,
no datum step) and keeps those within 60 m of the footprints' box. It thins, filters and reclassifies nothing. The tools
do read a node file as it is (LAZ 1.2, point format 1): checked on the Mac before the G10 run.

## What the fit says

863 polygons (11 of the audit's 874 are held source polygons, not rows of the plan).

| | Count |
|---|---|
| Measured | 735 |
| Not measured: multiple returns (a tree over it, or a rough roof) | 40 |
| Not measured: too few roof points | 52 |
| Not measured: no ground ring | 20 |
| Not measured: no roof in the 2020 lidar | 16 |

Of the measured: flat 455, one sloping plane 123, gable 20, hip 8, parts 65, poor 64.

## Against PLAYBOX Codex's audit (a different method on the same lidar)

The comparison is with the audit as **reissued on natively placed footprints** (2026-12-02, roof-levels.csv sha256
`d8e4af89…aa50eb83`; 874 roof levels: 693 agree, 63 low, 53 high, 36 not covered, 29 with no roof in 2020). Its first issue
read the roofs through the uncorrected roofprints and is superseded. Both measurements now read each roof where the lidar
has it, on the same native rings.

| The tool | Audit: flat / low-slope | pitched or multi-facet | mixed / unresolved | unresolved |
|---|---|---|---|---|
| flat | 445 | 5 | 5 | 0 |
| one plane or gable under 5 degrees | 94 | 0 | 4 | 0 |
| pitched, 5 degrees or more | 6 | 39 | 8 | 0 |
| parts | 33 | 4 | 28 | 0 |
| poor | 30 | 4 | 29 | 1 |
| not measured | 38 | 10 | 15 | 65 |

Against the audit's first issue the fits of run 2 gave 395 flat, 5 pitched and 474 held. One roof that passed then,
drcog318656, is held now: the reissue reads its two planes at 13.0 and 19.3 degrees, the tool's one-pitch gable is 16.3,
and R4 allows 3 degrees.

## Under the rule (roof_forms_rule.md)

- Flat, confirmed by both: 444.
- Pitched, R1 to R4: 13. After the aerial look (R5, roof_forms.aerial_looks.json): **3 may be built**:
  - drcog13105 (building 12826): shed, 12.3 degrees, residual 0.017 m over 285 points.
  - drcog15683 (building 15226): gable_long, 7.6 degrees, residual 0.118 m over 1272 points.
  - drcog318402 (building 329463): gable_short, 18.3 degrees, residual 0.064 m over 340 points.
  The other 10 are held on the look: drcog11801; drcog13952; drcog13953; drcog13958; drcog14816; drcog14818; drcog14819; drcog14820; drcog317273; drcog318482 (in shadow, an open canopy or
  shelter, too few points to tell its direction, or, for drcog11801, a small second facet at one corner that the one
  fitted plane does not model; each reason is in the looks file).
- Held: 427, each with its reason in roof_forms.compare.json (328 with a reason of the fit's own, 99 by the audit alone).
- Whole buildings: 40 of the 210 buildings here have EVERY roofprint confirmed by both measurements; none of those carries a pitched roof.
  A building is not stood in part, so none of the 3 pitched roofs above stands yet: each is in a building with a
  held roofprint.

## The pilot block

- drcog188, drcog189, drcog190 (building 173): flat, confirmed by both. The tool reads drcog189 and drcog190 as one
  plane at 1.3 and 1.4 degrees (the audit: 1.3 and 1.5), falling 0.81 m and 1.25 m across the roof; they stand
  flat. On the as-served roofprints the tool read a 1.82 m "parapet" on drcog188 off the walls of the taller tiers
  beside it; on the native rings it reads none, as the audit does.
- drcog103 (building 96): **held, in all three runs, by both measurements**. As served: no form holds it (flat 0.79 m,
  hip 0.77 m, ten flat parts 0.54 m). On the native rings: flat 0.79 m, hip 0.77 m at a pitch of 0.067, and eleven flat
  parts at 0.498 m, which the tool calls "parts" (run 2 read 0.502 m and called it "poor"; the tool's line is 0.5 m).
  Eleven level steps are not a roof form, and the rule holds "parts" as it holds "poor". The audit's reissue: heights agree (p95 22.64 m against the
  stereo 22.56 m), form "mixed/unresolved" (a dominant plane at 1.3 degrees holding 18.5 % of the samples).

### What building 96's roof is

3,203 roof points (run 2's, which sit within a centimetre of run 3's) on a 34.5 m (east-west) by 35.0 m roofprint. Heights are metres over the lidar ground; each value is
the median of a 2 m step along a 4 m wide strip ("." = under 4 points).

East to west (the east wall is on the left), strips at 10 m and 5 m south of the centre, through the centre, and 5 m and 10 m north of it:

    10 m south   .   20.3 21.3 22.1 22.3 22.2 22.4 22.3 22.3 22.3 22.2 22.2 22.3 22.3 22.2 21.3 20.3 19.7   (along the south wing's ridge)
     5 m south   .   19.7 20.0 19.7 19.7 19.7 19.9 20.2 20.2 20.2 20.3 20.7 21.5 22.1 22.2 21.3 20.3 19.7
     centre      .   19.4 19.4 19.5 19.5 19.6 19.6  .   21.5 21.5 21.2 22.7 22.5 22.1 22.3 21.2 20.2 19.7
     5 m north  19.8 20.0 20.1 20.1 20.2 20.2 19.9 20.1 20.1 20.2 20.3 20.7 21.4 22.1 22.3 21.2 20.3 19.7
    10 m north  22.6 22.6 21.5 22.1 22.2 22.2 22.1 22.2 22.2 22.2 22.3 22.2 22.2 22.4 22.2 21.3 20.3 19.7   (along the north wing's ridge)

The flat deck is the 19.4 to 19.6 m run at the east end of the centre strip; the 21.2 to 21.5 m after it is the skylight.
South to north, through the centre:

    19.8 20.4 21.5 22.5 22.1 21.0 20.1 20.3 21.5 21.4 20.1 20.0 20.9 22.0 22.4 21.5 20.4 19.7

So it is **a ring of pitched roof on three sides round a flat court that is open to the east wall**:

- three wings (north, west, south), each about 14 m deep, each a double pitch: up from about 19.7 m at the outer wall
  to a ridge at 22.3 to 22.5 m about 7 m in, and down again on the inside. The slope is about 24 to 28 degrees. The
  ridges meet at the north-west and south-west corners, and the roof is hipped at those corners and at the wings' east
  ends;
- a flat deck at 19.58 m (287 points, p10 to p90 19.45 to 19.81 m) in the court, about 10 m north to south, from 14 m
  east of the west wall to the east wall;
- on the deck's west side something about 12 m by 7 m that rises to 22.0 m (75 points): in the 2022 aerial a glazed
  pyramid skylight with plant beside it;
- a small block at the north wing's east end, at 22.6 m or more.

This is why neither measurement can name it. The tool's forms are one level, one plane, a ridge along the box, a
four-plane hip over the box, or flat parts; a four-plane hip over a 34.8 x 34.5 m box at this slope would peak about
8 m over the eaves, and the real ridge is 2.7 m over them.

**The form that would be needed** is one this folder's tools do not have: a constant-pitch hipped roof over a RING (the
roofprint less a traced court), with the court's deck flat inside it. As a check that this is the right family, and not
a fit the build may use: one pitch rising both from the outer walls and from the edge of a rectangular deck read off
the lidar holds 90 % of the ring's 2,731 points to 0.16 m (the tool's best is 0.50 m, in eleven flat steps). The other 9 % are along the
inside of the west wing, where the court's real edge and the skylight are not the rectangle that check assumed. Standing
building 96 with its roof therefore needs, in this order: the court's outline and the skylight traced from the lidar
and the aerial (the landmarks' route, or a ring form added to the fitter), an author form for a pitched ring with a deck,
and the gate's plane check extended to it. Until then it stays held; a flat top at 22.56 m, or a four-plane hip, would
each be a roof that is not there.
