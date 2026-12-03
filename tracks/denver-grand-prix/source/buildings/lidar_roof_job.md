# Roof forms from lidar: how roof_forms.fronting.json was made (2026-12-03)

Every step, the machine it ran on, and what it read and wrote. Nothing here was installed, and no lidar file is in the repo.

## First: the roofprints are 1.1 m off the lidar, and the fit corrects for it, declared

The roofprints of the building plan came from DRCOG's map service as WGS 84 lon / lat. The track's frame is NAD83(2011)
lon / lat written as WGS 84, which the lidar and the aerial share. Two registration audits on 2026-12-03 (the Mac's and
PLAYBOX Codex's, agreeing to 4 mm) put the service's data **0.866 m west and 0.713 m north** of where it belongs in that
frame. This folder's own check on the buildings agrees (a vector is the translation that moves the first onto the second,
metres east / north; medians with their quartiles):

| | East | North | On |
|---|---|---|---|
| roofprint to lidar roof outline | +0.90 (0.35 to 1.30) | -1.03 (-1.45 to -0.55) | 68 flat roofs, footprint_registration.py, G10 |
| ... after moving the roofprints +0.866 / -0.713 | +0.05 (-0.45 to 0.50) | -0.30 (-0.78 to 0.10) | 71, the same |
| roofprint to aerial edges | +0.80 (0.53 to 1.00) | -0.80 (-0.97 to -0.50) | 26 low roofs (6 to 10 m), aerial_registration.py, Mac |
| roofprint to lidar, those 26 | +1.08 (0.71 to 1.29) | -1.00 (-1.41 to -0.50) | |
| lidar to aerial, those 26 | -0.18 (-0.58 to 0.10) | +0.28 (-0.29 to 0.69) | |

East agrees with the audits to a few centimetres on every leg. North runs 0.1 m (aerial) to 0.3 m (lidar) more than the
audits' 0.713 m on the buildings; that is inside the spread from building to building (about 0.7 m), and it is not treated
as a second correction. The aerial leg does not remove relief displacement: only roofs of 10 m or lower were read, and
the lean is left in as scatter, so one building is good to about a metre.

What the machine that ran the extract does with coordinates: pyproj 3.8.0, PROJ 9.8.1, no grid files, network off;
EPSG:4326 to EPSG:32613 and EPSG:3857 to EPSG:32613 are plain projections with no datum step. So a first run read the
roofprints and the lidar at face value, 1.12 m apart.

**What was done about it.** Nothing in the tools and nothing in the plan was changed. The lidar tools were run on a COPY of
the footprints moved +0.866 m east, -0.713 m north (shift_footprints.py), so each roof is read where the lidar has the
building. roof_forms.fronting.json is that run; its "registration" block records the correction and both checks, and its
positions are moved back by the same vector, so the table describes each roof on the plan's own footprint. **The plan's
footprints still need the same correction** (the building plan's own change, not this folder's). PLAYBOX Codex has since
placed the roofprints natively; when those are the plan's, the fit is rerun on the plan's footprints as they then are,
with no shift, and this table is replaced.

How far the corrected copy is from those native roofprints (checked on the Mac, all 2,203 planned rings, vertex by
vertex): the native ring is the plan's ring moved 0.865 m east and 0.718 m south (5th to 95th percentile 0.864 to 0.867
and 0.716 to 0.720), and after that one shift no vertex differs by more than 8 mm. So the copy this fit ran on stands
within a centimetre of the native roofprints everywhere, and the rerun is expected to change no form; it is still owed.

How much it matters, same tool and tile, all 2,203 planned roofs:

| | Uncorrected | Corrected |
|---|---|---|
| flat | 602 | 668 |
| one plane | 181 | 186 |
| gable | 24 | 89 |
| hip | 5 | 20 |
| parts | 150 | 129 |
| poor (no form holds it) | 232 | 127 |
| not measured | 1,009 | 984 |
| residual, median / p90 | 0.35 / 0.62 m | 0.26 / 0.51 m |

## The steps

| Step | Machine | Command (from the repo root) | Result |
|---|---|---|---|
| The node list | Mac | (written from PLAYBOX Codex's roof-audit receipt) | `lidar_nodes.json`: 234 nodes, 66,238,425 bytes |
| Held nodes checked | Mac | SHA-256 of the 11-25 corridor fetch against the list | 176 of the 234 held, all matching; 58 missing |
| Fetch the rest | G10 | `python -I …/fetch_ept_nodes.py …/lidar_nodes.json <nodes>` | 58 fetched from the public USGS bucket (16,588,650 bytes), 0 failed; all 234 verified |
| One tile in metres | G10 | `python -I …/ept_nodes_to_tile.py …/lidar_nodes.json <nodes> source/bespoke/buildings.json <tile.laz>` | 9,951,032 points read (the audit's own count), 9,530,450 kept; EPSG:32613; peak 0.94 GB, 44 s |
| Registration, lidar | G10 | `python -I …/footprint_registration.py <tile.laz> source/bespoke/buildings.json …` | the table above; 58 s |
| Registration, aerial | Mac | `python -I …/aerial_registration.py <DRAPP 2022 tiles> source/bespoke/buildings.json <lidar result> …` | the table above; peak 0.66 GB, 26 s |
| The corrected copy | G10 | `python …/shift_footprints.py source/bespoke/buildings.json 0.866 -0.713 <copy>` | 2,203 footprints |
| Roof points | G10 | `python -I tools/lidar_roof_forms.py extract <copy> points.npz data/centerline.local.json <tile.laz>` | 2,203 footprints, 1,795,606 roof points, 219,776 edge-band points |
| Fit | G10 | `python tools/lidar_roof_forms.py fit points.npz <copy> roof_forms.all.json` | the "Corrected" column above; extract + fit peak 1.25 GB, about 190 s |
| Pack | Mac | `python pack_roof_forms.py roof_forms.all.json points.npz <audit csv> <tile sha256> roof_forms.fronting.json --shift 0.866 -0.713 <before> <after>` | the 863 polygons the audit also measured |
| Compare and judge | Mac | `python roof_forms_compare.py <reissued audit csv>` | `roof_forms.compare.json` |

The G10 runs under the job runner's cap (4 GB, lowest CPU and disk priority); the tools went over as an archive of commit
34a386f3 and ran unchanged. Checksums: tile `fa0a3458…ced2062`, points `3589c1af…18deaa7b`, fit output
`291c2faf…4182789` (in full in roof_forms.fronting.json).

## Why the nodes are turned into a tile first

The public Entwine nodes are in EPSG:3857. At Denver one of its units is about 0.77 m on the ground, and both lidar
tools read their horizontal thresholds in the tile's own units, so read as they are the 0.75 m inset, the ground rings
and the 1 m cover cells would each be about 23 % short. `ept_nodes_to_tile.py` projects the points to EPSG:32613 (metres,
no datum step) and keeps those within 60 m of the footprints' box. It thins, filters and reclassifies nothing. The tools
do read a node file as it is (LAZ 1.2, point format 1): checked on the Mac before the G10 run.

## What the corrected fit says

863 polygons (11 of the audit's 874 are held source polygons, not rows of the plan).

| | Count |
|---|---|
| Measured | 734 |
| Not measured: multiple returns (a tree over it, or a rough roof) | 41 |
| Not measured: too few roof points | 52 |
| Not measured: no ground ring | 20 |
| Not measured: no roof in the 2020 lidar | 16 |

Of the measured: flat 456, one sloping plane 122, gable 21, hip 7, parts 63, poor 65.

## Against PLAYBOX Codex's audit (a different method on the same lidar)

The comparison is with the audit as **reissued on natively placed footprints** (2026-12-02, roof-levels.csv sha256
`d8e4af89…aa50eb83`; 874 roof levels: 693 agree, 63 low, 53 high, 36 not covered, 29 with no roof in 2020). Its first issue
read the roofs through the uncorrected roofprints and is superseded. Both measurements now read each roof where the lidar
has it, by different routes: the audit through DRCOG's native coordinates, this fit through the declared shift.

| The tool (corrected) | Audit: flat / low-slope | pitched or multi-facet | mixed / unresolved | unresolved |
|---|---|---|---|---|
| flat | 446 | 5 | 5 | 0 |
| one plane or gable under 5 degrees | 94 | 0 | 4 | 0 |
| pitched, 5 degrees or more | 6 | 38 | 8 | 0 |
| parts | 31 | 4 | 28 | 0 |
| poor | 31 | 4 | 29 | 1 |
| not measured | 38 | 11 | 15 | 65 |

Against the first issue the same fits gave 395 flat, 5 pitched and 474 held. With the reissue 57 held roofs became flat
by both, 7 flat roofs became held, and one pitched roof (drcog318656) became held: the reissue reads its two planes at
13.0 and 19.3 degrees, the tool's one-pitch gable is 16.3, and R4 allows 3 degrees.

## Under the rule (roof_forms_rule.md)

- Flat, confirmed by both: 445.
- Pitched, R1 to R4: 13. After the aerial look (R5, roof_forms.aerial_looks.json): **4 may be built**:
  - drcog11801 (building 11561): shed, 18.9 degrees, residual 0.059 m over 68 points.
  - drcog13105 (building 12826): shed, 12.3 degrees, residual 0.017 m over 284 points.
  - drcog15683 (building 15226): gable_long, 7.6 degrees, residual 0.118 m over 1271 points.
  - drcog318402 (building 329463): gable_short, 18.3 degrees, residual 0.065 m over 339 points.
  The other 9 are held on the look: drcog13952; drcog13953; drcog13958; drcog14816; drcog14818; drcog14819; drcog14820; drcog317273; drcog318482 (in shadow, an open canopy or
  shelter, or too few points to tell its direction; each reason is in the looks file).
- Held: 425, each with its reason in roof_forms.compare.json (326 with a reason of the fit's own, 99 by the audit alone).
- Whole buildings: 41 of the 210 buildings here have EVERY roofprint confirmed by both measurements; none of those carries a pitched roof.
  A building is not stood in part, so none of the 4 pitched roofs above stands yet: each is in a building with a
  held roofprint.

## The pilot block

- drcog188, drcog189, drcog190 (building 173): flat, confirmed by both. The tool reads drcog189 and drcog190 as one
  plane at 1.3 and 1.4 degrees (the audit: 1.3 and 1.5), falling 0.81 m and 1.25 m across the roof; they stand
  flat. With the uncorrected roofprints the tool read a 1.82 m "parapet" on drcog188 off the walls of the taller tiers
  beside it; corrected, it reads none, as the audit does.
- drcog103 (building 96): **held, both ways, by both measurements**. Uncorrected: no form holds it (flat 0.79 m, hip
  0.77 m, ten flat parts 0.54 m). Corrected: the same (flat 0.79 m, hip 0.77 m at a pitch of 0.067, eleven flat parts
  0.50 m): the correction gains 0.03 m and changes nothing. The audit's reissue: heights agree (p95 22.64 m against the
  stereo 22.56 m), form "mixed/unresolved" (a dominant plane at 1.3 degrees holding 18.5 % of the samples).

### What building 96's roof is

3,203 roof points on a 34.5 m (east-west) by 35.0 m roofprint. Heights are metres over the lidar ground; each value is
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
the lidar holds 90 % of the ring's 2,731 points to 0.16 m (the tool's best is 0.50 m). The other 9 % are along the
inside of the west wing, where the court's real edge and the skylight are not the rectangle that check assumed. Standing
building 96 with its roof therefore needs, in this order: the court's outline and the skylight traced from the lidar
and the aerial (the landmarks' route, or a ring form added to the fitter), an author form for a pitched ring with a deck,
and the gate's plane check extended to it. Until then it stays held; a flat top at 22.56 m, or a four-plane hip, would
each be a roof that is not there.
