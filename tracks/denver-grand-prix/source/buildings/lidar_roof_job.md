# Roof forms from lidar: how roof_forms.fronting.json was made (2026-12-03)

Every step, the machine it ran on, and what it read and wrote. Nothing here was installed, and no lidar file is in the repo.

| Step | Machine | Command (from the repo root) | Result |
|---|---|---|---|
| The node list | Mac | (written from PLAYBOX Codex's roof-audit receipt) | `lidar_nodes.json`: 234 nodes, 66,238,425 bytes |
| Held nodes checked | Mac | SHA-256 of the 11-25 corridor fetch against the list | 176 of the 234 held, all matching; 58 missing |
| Fetch the rest | G10 | `python -I …/fetch_ept_nodes.py …/lidar_nodes.json <nodes>` | 58 fetched from the public USGS bucket (16,588,650 bytes), 0 failed; all 234 verified |
| One tile in metres | G10 | `python -I …/ept_nodes_to_tile.py …/lidar_nodes.json <nodes> source/bespoke/buildings.json <tile.laz>` | 9,951,032 points read (the audit's own count), 9,530,450 kept; EPSG:32613; peak 0.94 GB, 44 s |
| Roof points | G10 | `python -I tools/lidar_roof_forms.py extract source/bespoke/buildings.json points.npz data/centerline.local.json <tile.laz>` | 2,203 footprints, 1,799,249 roof points, 181,014 edge-band points |
| Fit | G10 | `python tools/lidar_roof_forms.py fit points.npz source/bespoke/buildings.json roof_forms.all.json` | flat 602, shed 181, parts 150, poor 232, gable 24, hip 5, not measured 1,009; extract + fit peak 1.22 GB, 187 s |
| Pack | Mac | `python pack_roof_forms.py roof_forms.all.json points.npz <audit csv> <tile sha256> roof_forms.fronting.json` | the 863 polygons the audit also measured |
| Compare and judge | Mac | `python roof_forms_compare.py <audit csv>` | `roof_forms.compare.json` |

The G10 runs under the job runner's cap (4 GB, lowest CPU and disk priority); the code went over as an archive of commit
34a386f3 and the tools ran unchanged. Checksums: tile `fa0a3458…ced2062`, points `ddad1ceb…1d5bff8d`, fit output
`4b029650…78fff18b` (in full in roof_forms.fronting.json).

## Why the nodes are turned into a tile first

The public Entwine nodes are in EPSG:3857. At Denver one of its units is about 0.77 m on the ground, and both lidar
tools read their horizontal thresholds in the tile's own units, so read as they are the 0.75 m inset, the ground rings
and the 1 m cover cells would each be about 23 % short. `ept_nodes_to_tile.py` projects the points to EPSG:32613 (the
same datum, metres) and keeps those within 60 m of the footprints' box. It thins, filters and reclassifies nothing.
The tools do read a node file as it is (LAZ 1.2, point format 1): checked on the Mac before the G10 run.

## What the fit says

863 polygons (11 of the audit's 874 are held source polygons, not rows of the plan).

| | Count |
|---|---|
| Measured | 718 |
| Not measured: multiple returns (a tree over it, or a rough roof) | 68 |
| Not measured: too few roof points | 45 |
| Not measured: no ground ring | 19 |
| Not measured: no roof in the 2020 lidar | 12 |
| Not measured: not covered | 1 |

Of the 718: flat 406, one sloping plane 108 (79 of them under 5 degrees), gable 9, hip 2, parts 74, poor 119.
Residuals: flat p50 0.29 m, p90 0.44 m; one plane p50 0.27 m, p90 0.43 m.

## Against PLAYBOX Codex's audit (a different method on the same lidar)

| The tool | Audit: flat / low-slope | pitched or multi-facet | mixed / unresolved | unresolved |
|---|---|---|---|---|
| flat | 385 | 16 | 5 | 0 |
| one plane or gable under 5 degrees | 76 | 0 | 5 | 0 |
| pitched, 5 degrees or more | 7 | 28 | 3 | 0 |
| parts | 33 | 9 | 32 | 0 |
| poor | 62 | 8 | 48 | 1 |
| not measured | 39 | 14 | 27 | 65 |

Where both find one clean plane the slopes agree closely (19.1 against 19.2 degrees, 12.3 against 12.3, 22.3 against
22.3, 9.5 against 9.4). The 16 "flat here, pitched there" are small roofs (most under 110 points) at 5 to 9 degrees,
where this tool takes the simpler form when the residuals are within 0.05 m. They are held.

## Under the rule (roof_forms_rule.md)

- Flat, confirmed by both: 366.
- Pitched, R1 to R4: 9. After the aerial look (R5, roof_forms.aerial_looks.json): **3 may be built**: drcog15683
  (building 15226, a shallow gable, 7.7 degrees), drcog13105 (building 12826, one plane, 12.3 degrees), drcog11801
  (building 11561, one plane, 19.1 degrees). The other six are held on the look: two in deep shadow, two that read as
  open canopies, one with 52 points and an unclear direction, one at the 5 degree divide that reads as flat with a rim.
- Held: 505, each with its reason in roof_forms.compare.json.

None of the three stands yet: each belongs to a building whose other roof levels are still held (building 15226: 2 of 6
confirmed), and a building is not stood in part.

## The pilot block

- drcog188, drcog189, drcog190 (building 173): flat, confirmed by both. The tool reads drcog189 and drcog190 as one
  plane at 1.4 degrees (the audit: 1.4 and 1.5), falling 0.85 m and 1.24 m across the roof; they stand flat.
  This tool read a 1.82 m "parapet" on drcog188 from the walls of the taller tiers on three of its sides; the audit
  found no continuous rim, and none is built.
- drcog103 (building 96): **held**. No form holds it (flat 0.79 m, hip 0.77 m, ten flat parts 0.54 m, all over the
  tool's 0.5 m). The 2022 aerial shows why: a ring of hipped clay tile round a glazed pyramid skylight and a flat plant
  deck that reaches the east wall. Measured by distance inside the walls, the roof rises from 19.7 m at the edge to
  22.3 m about 7 m in, then falls to about 20 m in the middle. A single hip on its 34.8 x 34.5 m box at the measured
  26 degrees would peak about 8 m over the eaves; the real ridge is 2.6 m over them. Standing it needs a roof built
  from parts the fit does not have: the ring's outer and inner slopes on three and a half sides, the flat deck, the
  skylight. That is a traced roof (the landmarks' route), not a fitted form.
