# Denver Grand Prix — the lap's widths, kerbs, medians, bridge decks and Stout's portals

*2026-11-24/25, read on the Mac for the Denver 0.1.0 build-out (Tracks:Mac's brief; Kevin: "When these are installed, I
want you to tag team the Denver Grand Prix build out"). Data only: no track config, no Blender scene.*

```bash
PY=/Volumes/Sundowning/Claude/airoso-data/venv/bin/python   # numpy, scipy, laspy+lazrs, tifffile, pyproj
PYTHONUTF8=1 $PY tracks/denver-grand-prix/source/widths/widths.py   # about 40 s on the Mac
```

Inputs are the files in `source/survey/DATA.md` (outside git): the 2020 lidar corridor and the 2022 DRAPP 3-inch tiles.
The first run writes a lidar corridor cache to `<data>/widths-cache/`.

## Files

| File | What |
|---|---|
| `widths.json` | Every 2.5 m along OSM's lap line (2,659 stations, 6,646 m): both edges as an offset from the line, lap-frame E/N and lon/lat, grade, source, both readings, the kerb step height, the aerial−lidar difference, raised medians, and whether another OSM carriageway lies between the kerbs |
| `stretches.json` | Per contiguous OSM way, 101 stretches: width p10/p50/p90, grades, confidence, the measured gutter pan, two-reading count and disagreement (>0.3 m) with its runs, share spanning an opposing carriageway |
| `bridges.json` | Blake over Cherry Creek and W 14th Ave's bridge: the deck from class 17 lidar, its profile along (every 2 m) and across (every 0.5 m at mid-span), and the ground at both abutments |
| `review_edges.json` | The edges Kevin has reviewed, per station and side, applied over `widths.json` by the draft (`draft_line.widths.review_edges`). Areas 2, 3, 6, 7 and 11 are his own drawn traces (2026-11-30); areas 1, 4 and 5 were added on 2026-12-02, each run checked against the 2022 aerial first. `meta.added_20261202` lists every run, what the check found, and what was not taken and why |
| `stout_portals.json` | Stout under the Convention Center: both portals' widths, road height, the covered span, and the inside declared |
| `widths.py` | How it was read. Every tuning value is `[invented]` and written into each file's `meta.tuning_invented` |

**Frame:** ENU metres about the Colfax / Sherman crosswalk (−104.9849, 39.7401), using the aerial engine's
metres-per-degree series (`scripts.aerial.engine.ortho.mpd`). This is the survey's frame (PR 66, `lapgeo.py`). `s` runs
in driving order from the S/F crosswalk. Offsets are across the line, **+ is the driver's left**. Each edge also carries
lon/lat, so nothing downstream depends on this frame.

## How the edges were read

The engine's edge reader (`scripts/aerial/engine/edges.py`) was tried first and is not used. Downtown, asphalt meets a
concrete gutter pan, a kerb and a concrete sidewalk. All three pass its near-neutral pavement test, so its score does not
fall at the kerb. Its colour tuning has no upper luminance bound to configure. The reader here uses the engine's frame,
geometry and running medians with a section rule for a city street:

1. **Kerb face, from the lidar (2020-05-27, class 2 ground):** returns within ±2.5 m along the station, binned 0.25 m
   across. The face is the first outward place past 1.5 m where the ground steps up 0.06–0.40 m and stays up.
   - Parked cars do not interfere: they are not class 2.
   - The road's grade along the station is taken out first: a fit of z on along / across over the road core
     (|offset| ≤ 3 m), trimmed and refitted, then the along-road slope is removed from every return. Without it a 5–6 %
     hill spreads every bin by about ±14 cm and the 6 cm step test fires on noise. That was the first version's false
     "kerbs" 2–3 m into Colfax's lanes at the start line, found by the build on 2026-11-25.
   - The search runs free from the line. An earlier pass tied it to an asphalt reading, and bike-lane paint, a concrete
     lane or a tower's shadow carried it off the kerb (seen on stills at 14th Ave and 15th St).
2. **Asphalt edge, from lidar intensity:** asphalt returns near 0; concrete and paint return 500–3,000. The edge is a
   rise of 400 over the road that holds for 0.5 m. Streets that are concrete across the whole section give no reading.
3. **Asphalt edge, from the 2022 aerial:** the same rule on luminance, a rise of 30, as the second source.
4. **Gutter pan:** measured per way as kerb face minus asphalt edge. **Lap-wide median 0.49 m left, 0.46 m right.** That
   matches a 1.5 ft pan, which is a check on the method; the pan figure itself is the median of the readings.
5. **Edge of record:**
   - the kerb face, graded `measured`;
   - else the asphalt edge plus the way's pan: `measured` when the intensity and aerial readings agree within 0.3 m,
     `detected` from one;
   - else filled linearly along s, graded `inferred`, with its reason: `mouth` (another road's edge, more than 1.6× the
     side's running median and 2 m out), `no_reading`, or covered.

   The record is smoothed by a 5-station running median.

**Grades, all 5,318 edges:** 3,818 measured (72 %), 219 detected (4 %), 1,281 inferred (24 %). Inferred breaks down as
276 under Stout's roof, about 330 at junction mouths, and the rest unread.

**Checked by eye** on the aerial, with the edges drawn (stills in `stills/`, five places; more were looked at):
- the kerbs sit on the kerbs on Colfax at Civic Center, 14th Ave at Kalamath, Speer at the Blake split, Kalamath and
  Santa Fe (including the brick median between them), and Colfax at the Capitol;
- junction mouths are bridged straight across;
- 15th St in a tower's shadow reads its kerbs; the aerial cannot see them there, the lidar can.

## Two sources: where they disagree

The brief asks where the aerial and the lidar disagree by more than 0.3 m. Where the lidar has a kerb face, the aerial's
asphalt edge plus the pan is compared with it; elsewhere the aerial is compared with the intensity edge.

- **1,924 edges have both readings; 1,416 (74 %) differ by more than 0.3 m.** The median difference is +0.06 m, and the
  16th–84th percentile range is -1.6 to +4.1 m.
- The aerial is the weak reading. It reads a parked car, a tree lawn, a crosswalk bar or a shadow as the edge.
- So the **position of record rests on the lidar**, and the disagreement is mostly the aerial failing, not two good
  readings in conflict.
- Every station carries `aerial_minus_lidar_m` and `disagree`; every stretch lists its disagreement runs.

## Per leg

Width is the p50 of the kerb-to-kerb record. Measured is the share of edges graded measured.

| Leg | s (m) | Width p50 (m) | Measured | Aerial vs lidar >0.3 m |
|---|---|---|---|---|
| Colfax WB to Speer NB | 0–1175 | 12.8 | 72 % | 317 of 461 |
| Speer NB to Stout | 1178–1325 | 16.2 | 76 % | 33 of 51 |
| Stout to 15th St (incl. 344 m covered) | 1328–1905 | 9.8 | 26 % | 23 of 26 |
| 15th St to Blake | 1908–2642 | 17.8 | 78 % | 177 of 188 |
| Blake to Speer SB | 2645–2945 | 16.6 | 73 % | 79 of 81 |
| Speer SB to Kalamath | 2948–3748 | 15.7 | 79 % | 182 of 281 |
| Kalamath S to W 14th Ave | 3750–4138 | 19.6 | 77 % | 47 of 47 |
| W 14th Ave to Santa Fe | 4140–4202 | 12.0 | 67 % | 2 of 3 |
| Santa Fe N to Colfax | 4205–4392 | 21.1 | 84 % | 23 of 25 |
| Kalamath NB branch to Speer SB | 4395–4540 | 19.4 | 63 % | 17 of 17 |
| Speer SB to W 14th Ave | 4542–4882 | 16.0 | 76 % | 47 of 98 |
| 14th Ave E to Logan | 4885–6250 | 13.7 | 79 % | 347 of 490 |
| Logan N to Colfax | 6252–6430 | 12.0 | 69 % | 57 of 72 |
| Colfax W to S/F | 6432–6645 | 19.7 | 81 % | 65 of 84 |

Per-way detail, with confidence `high` / `medium` / `low`, is in `stretches.json`. Of the 6,646 m, `high` covers about
4.7 km, `medium` 1.2 km and `low` 0.1 km; the covered 342 m has none.

## Read this before cutting the road

- **Kerb to kerb, not lane to lane.** Where OSM maps a street as two one-way ways with only paint between them (Colfax
  east of Logan and at the Capitol, parts of Kalamath / Santa Fe, 15th at Blake), the two kerbs hold the other direction
  too. The width is then the whole street's.
  - `opposing_carriageway_within` marks those stations: 171 of 2,659, with the other way's offset and id.
  - The painted divider (double yellow) is in PR 66's `paint.json`.
  - Whether the race uses the whole street there is the build's call.
- **A raised median on the lap's side is a kerb face here.** Colfax at Civic Center and Speer's parkway read to the
  median kerb. Where the lidar also finds the median's far face it is listed in `medians`, raised, with both offsets.
- **Painted medians are not read here.** They are in PR 66's `paint.json`.
- **Kerb type** is recorded as the step height (`kerb_step_m`, p50 per stretch). Vertical kerbs read 0.10–0.18 m;
  mountable or rolled kerbs are not told apart.
- **Concrete streets** (parts of Colfax at Civic Center, 15th, 14th Ave): no asphalt reading from either source; the
  kerb face alone carries them.
- **Junctions:** the edge is carried straight across each mouth (`inferred`, `mouth`). The mouths' own returns and
  radii are the junction step's job, from OSM and the aerial.
- **State:** the 2022 aerial and the 2020 lidar (D8: Colfax as it stood before the bus-lane rebuild). OSM's present-day
  bus lanes are not built.

## Bridge decks (class 17 lidar)

| Bridge | s (m) | Deck p50 z | Ground before / after | Deck edges (offset, class 17 p2/p98) |
|---|---|---|---|---|
| Blake St over Cherry Creek | 2780.0–2822.5 (42.5 m of deck returns; OSM's way is 39 m) | 1584.60 | 1584.39 / 1584.68 | −7.89 / +8.52 |
| W 14th Ave over Cherry Creek | 4895.0–4937.5 (42.5 m; OSM 42 m) | 1591.05 | 1590.95 / 1590.98 | −7.63 / +8.70 |

Both decks sit within 0.25 m of the ground at their abutments: no hump to model, a deck held level between
abutments. The profiles in `bridges.json` hold the detail; the edges include the parapets' returns.

## Stout under the Convention Center

- **Covered span:** OSM way 453022192, `tunnel=building_passage`, `covered=yes`, `maxheight=5`, 2 lanes; s 1387.5–1730.0
  on this line.
- **Entry (south-west):** 7.9 m kerb to kerb (left 3.62 / right 4.25), road z 1589.26.
- **Exit (north-east, at 14th St):** 6.0 m (3.00 / 3.00), road z 1591.67.
- **Clear height:** 5.0 m, OSM-tagged and not measured. The lidar sees the roof, not the soffit: the structure top within
  8 m is 1628.7 m at the entry.
- **Inside:** `between measured portals [invented]` (Tracks:Mac's call for tonight). The edges are interpolated linearly
  from portal to portal. No source sees under the roof; a capture by Kevin would replace it.

## Corrections

**2026-11-25: the along-road grade.** The build found the left "kerb" 2.25–3.25 m off the line on Colfax westbound
from Grant through the start/finish (s 6602.5–62.5), inside the painted lanes. It was false: the 5.6 % fall from
Sherman, left in the ±2.5 m window, read as steps. The grade is now removed before binning (method item 1). What the
lidar and the aerial show there:

- **s 6602.5 to about 45 (Grant to just west of Sherman, the grid and the S/F): no raised median.**
  - Colfax is one paved street, the two directions divided by paint: PR 66's double yellow at about +5.5 m, the eastbound
    carriageway's OSM line at +10.2 to +11.5 m.
  - Left edge of record = **Colfax's south kerb, +16.75 to +17.5 m** (about +21 to +25 at the Sherman mouth, s 6640–0).
  - Width kerb to kerb about 20.5 m. Flagged `opposing_carriageway_within`.
- **From about s 47.5 west to s 95: a raised, planted median** (trees in the middle of Colfax on the aerial).
  - Near face **+5.0 to +6.25 m**.
  - Crowned top up to 0.37 m.
  - **Far face about +10 m** from the 1 m profile. The `medians` list reads the far face early (+7.6 to +8.6) on this
    crowned top; take +10 m here.
  - The record's left edge is the near face: carriageway about 10 m.
- **s 100–120:** the median opens (no reading, interpolated), and it resumes at s 125.

Other stretches the fix moved by more than 0.5 m (p50), 38 in all, mostly on grades:
- East 14th Ave, Lincoln to Logan (6 %): 8.1–13.6 m became 13.5–17.8 m, checked on the aerial at s 6000.
  - At s 6180 the north edge reads the back of the walk for about 20 m in front of one building (tree pits break the
    kerb line). That is a known check item.
- 15th St, Blake, Auraria Pkwy, Kalamath and Speer moved by 1–3 m either way.
- Kalamath at the Colfax crossing (s 3945–3965) now reads 37 m: Kalamath and Santa Fe together, junction, flagged.

## Kevin's reviewed edges, 2026-12-02 (areas 1, 4, 5)

Kevin answered "Build to this trace" for areas 1, 4 and 5 of the edge review (Apple TV and iPad, 2026-12-01). Areas 4 and
5 were automatic traces, and an automatic trace is a kerb only where the lidar confirmed it. Each run was put over the
DRAPP 2022 aerial before it went in:

- **Taken as traced** where the aerial shows the line on the kerb: Kalamath southbound's median kerb (s 3817.5-3940),
  the Kalamath branch's east kerb at the bus stop (s 4442.5-4470), 15th St's west kerb past the 16th St crossing
  (s 2447.5-2510).
- **Area 1, Colfax from Grant to Sherman (s 6580-6632.5):** his two hand-drawn lines, each fitted as one straight kerb.
  They are the 2022 kerbs, 20.3 m apart; the city's 2024 section A-A says 64 ft (19.51 m). Nothing shows which, if any,
  kerb moved, so the outer kerbs stand as `source/survey/colfax_today/COLFAX-TODAY.md` (PR 66) already says.
- **15th St's east kerb (s 2350-2412.5, 2450-2480):** the approved trace follows the bus lane's joint, about 2.9 m inside
  the kerb. The kerb is set parallel to it at the lidar's kerb steps, which drops the lidar's reads of the sidewalk's
  back (11.25-12.75 m, up to 3.2 m too wide).
- **Not taken:** every stretch where the trace was only carried through and sits off the kerb (a median's far face, a
  sidewalk, a paint line), the junction mouths, and Colfax west of Sherman, which the 2024 rebuild changed.
- **Found, and changed the same day in its own change (next section):** the Kalamath branch's west kerb through the bend
  beside the light rail (s 4492.5-4527.5).
- On the three stretches checked, the aerial's kerb head lies 0.5-0.8 m inside the lidar's kerb step. The new runs keep
  the lidar's convention, like the rest of the lap. Not resolved.

## The Kalamath branch's west kerb beside the light rail, 2026-12-02 (s 4492.5-4527.5)

Kevin, 2026-12-02: "i will always opt for quality over speed, realism over creating things, smoothness over jagged".

- **What was wrong:** through the bend where the Kalamath branch swings north-east to Speer, the lidar's left kerb step
  is 14.75-16 m out. That is the far side of the light-rail trackway: between the street and that step lie the
  sidewalk and both tracks. The road was built that wide, and the corner onto Speer (`route.fillet.corners`, "North
  Kalamath Street -> North Speer Boulevard") was sized from it: half width 10.5 m before the apex, radius 16.3 m.
- **What the 2022 aerial shows:** the asphalt ends 4.66-4.89 m left of the line at every station from s 4477.5 to
  4522.5 (the strongest dark-to-light step between 3.6 and 7.2 m out, the picture averaged 1.2 m either way along the
  street). At s 4477.5-4490, where the lidar's kerb is this street's kerb (5.73-5.75 m), the same reading is
  4.81-4.96 m: the lidar's kerb step stands 0.87 m beyond the aerial's asphalt edge.
- **What is built now** (`review_edges.json`, source `aerial_fit`): the aerial readings fitted as one straight piece in
  offset space (Theil-Sen; residuals 0.05 m median, 0.10 m largest; one reading, 5.57 m at s 4507.5, left out), moved
  out by that 0.87 m so the run keeps the lap's lidar convention. Left edge 5.71 m at s 4492.5 to 5.53 m at 4527.5;
  largest step station to station 0.013 m; it joins s 4490 (5.75 m) with a step of 0.04 m. The two crosswalk stations
  (4525, 4527.5) read paint and are not in the fit; the kerb runs on to the crosswalk's far side in the picture.
- **The corner follows:** the entry is 11.6 m kerb to kerb, so half 5.8 m (was 10.5); after the apex 10.25 m.
  `radius_m` = 6.0 + (5.8 + 10.25) / 2 = 14.0 (was 16.3). On the finished line the entry's two edges are within
  0.15 m of the kerbs.
- **Still off: the inside edge round the island's tip.** The island's kerb return was measured on the 2022 aerial
  (`page/edit/crop_04.jpg`, 7.6 cm, digitised by eye, about 0.2-0.3 m): the asphalt's edge turns 111 degrees on a
  radius of 4.95 m about E -1257.7, N 103.7, its tip at E -1257.2, N 108.6; it leaves the island's west face at
  E -1261.4, N 107.2 and meets the Speer kerb at E -1253.3, N 105.6. (On the lap's lidar convention the kerb face
  stands 0.87 m behind that edge on this street, so about 4.1 m.) Against that asphalt edge the built inside edge
  stands on the island by 0.9 m fifteen metres before the tip, 2.5 m where the return begins, 2.7 m at the tip and
  1.3 m where it ends (3.6-4.3 m before this change), and within 0.55 m of the Speer kerb's face from there on
  (+0.65, then 0.1-0.5 m short). **No setting carries the curve.** The corner's own radius was tried at 14.0, 13.0 and
  11.0 m (PLAYBOX Codex's review of PR #71, 2026-12-02, asked for a measured curved return): the built edge at the tip
  moved by under 0.3 m. Inside a corner's zone the draft runs both edges linearly between the zone's ends, so station
  edges and overrides are not read there, and the assembler then smooths the centre line with a Gaussian of 6 m
  twice, which holds the tightest bend the ribbon can make to about 13-14 m on its centre: an 11.5 m road cannot wrap
  a 4-5 m return. It needs the engine: either a per-corner weaker line smoothing, or an inside edge given as its own
  curve (the asymmetric ribbon turn 12 also needs).
- **Side effect, stated:** the corner's line is 1.9 m longer before the edges move it, so every 3 m point after it
  (v1585 to the seam) sits 1.7-2.1 m further along the same line, and the lap has one point more (2185). Those points
  stay within 0.19 m of the old line, and their widths within 0.5 m where a station's width steps.
  So an index after v1553 names a place about 2 m further on. Every vertex reference was compared by position
  with the line before this change (2026-12-03, after PLAYBOX Codex's review): two sign corners and five stated
  hosts stood more than half a spacing (1.5 m) from their places and are re-pointed to the nearest vertex:
  `signs.json` DGP-V1683 -> DGP-V1684, DGP-V2137 -> DGP-V2138; the `draft_line.mouths.exclude` notes' v1612,
  v1614, v1618, v1685, v2137 -> v1613, v1615, v1619, v1686, v2138. DGP-V1571, v1571 and v1573 are within 1.5 m and
  stay. No reference in `race.corridor` or the layouts lies after v1553 (all are v83 or lower).
- **Not changed:** the trackway is not carriageway and nothing is built on it. The left edge at s 4530-4540 is the
  junction with Speer (inside the corner's zone).
- **Maker:** `make_review_edges_20261202_bend.py`, beside the review's other makers on the Mac (machine paths, so not in
  the repository); its sha256 is in the file's `added_20261202_bend.inputs`.

## The built edge, 2026-12-03: mouths and false reads beside the reviewed runs

PLAYBOX Codex cut the **built** road mesh at these stations (its Windows review of PR #70, 2026-12-02) and found the
boundary's offset changing 0.96 m in 2.5 m at Sherman, 0.41 m on the Kalamath branch and 0.41 m beside Kalamath's
median. The 12-02 "largest step" figures were taken on the station offsets inside each run; they did not describe what
was built. Kevin, 2026-12-02: "smoothness over jagged".

**Why the built edge is not the station offset.** The assembler smooths the centre line (a Gaussian of 6 m, twice) and
not the width. An abrupt change in either side's edge therefore bends *both* built edges for about 10 m either way. A
mouth where the lidar found kerb steps inside the side street, or a false read, does that to the run beside it: at
s 6632.5 the built south edge stood 2.45 m outside Kevin's line, at s 6580 1.85 m inside it.

**What changed (`review_edges.json`, source `kerb_bridged`, 85 station-sides in 9 bridges):** the kerb line is carried
straight across each such mouth or false read, between the kerb either side, as `widths.py` already does at the mouths
it could not read. Each was looked at on the 2022 aerial:

| Where | Side | Stations set (s) | The lidar read | Now |
|---|---|---|---|---|
| Colfax across Sherman's south leg | left | 6635-12.5 | 17.5-25 m (steps inside the Capitol's drive) | 17.22 to 17.25 m |
| Colfax just west of Grant | left | 6557.5-6577.5 | 9.5-15.5 m (not a kerb: two lanes of traffic) | 16.25 to 16.54 m |
| Colfax across Grant's south leg | left | 6512.5-6542.5 | 3.0-14.2 m (open intersection) | 14.75 to 16.5 m |
| Colfax across Grant's north leg | right | 6525-6550 | 3.5-4.52 m (one aerial read in the mouth) | 3.0 to 3.93 m |
| 15th St across the 16th St Mall | right | 2415-2447.5 | 5.2-10.25 m (inside the right-hand lane) | 9.39 to 9.78 m |
| 15th St across the 16th St Mall | left | 2427.5-2445 | 8.3-11.0 m (the Mall's plaza corner) | 8.0 to 9.22 m |
| Kalamath branch, the median's nose | left | 4415-4427.5 | 10-22.5 m (open junction; the divider cap rules) | 8.05 to 5.75 m |
| Kalamath branch across the east leg | right | 4415-4425 | 9.5-12.1 m (the corner's return) | 9.34 to 8.5 m |
| Kalamath across the slip lane and island | right | 3925-3942.5 | 6.3-14.0 m | 10.0 to 9.41 m |

The 12-01 left fill of s 6512.5-6525 is gone from `track.config.json`; the Grant bridge covers it.

**The measure.** The built 1ROAD boundary cut along each station's own normal (PLAYBOX's cut; the Mac reproduces its
three numbers within 4 mm, and exactly from the draft by applying the assembler's own line smoothing). Two figures per
stretch: the change in offset per 2.5 m (PLAYBOX's), and how far each cut stands off the chord of its two neighbours in
the world (a kink). The first also carries the survey line's own jogs: at Grant the OSM line steps about 1 m across the
intersection, so a straight kerb still reads 0.35 m per 2.5 m there. The second is what is judged: 0.05 m `[invented]`.

**Kept, because the street does it:** 15th St's east kerb comes in 4 m over s 2482.5-2497.5 (a kerb extension; 14
kerb steps at 5.5-5.75 m follow it); the Kalamath branch's east kerb comes in 1.4 m into the bend from s 4467.5.

**Found, not changed:**
- Kalamath's median (s 3880-3982.5, and s 3995-4100 / 4280-4432.5 on the lap's other pass): the built edge is the
  divider between the lap's two directions (`draft_line.py`'s cap: half the distance between the two lap lines less
  1.8 m), not the kerb. On the southbound pass it stands 1.2-2.3 m inside the median's west kerb, which the 12-02 run
  set at 8.5 m; that run only governs s 3817.5-3877.5. The cap needs its own change (the real median is about 2.6 m
  wide; the two ribbons' edge strips need 3.6 m).
- Colfax's south edge west of Sherman (s 40-55) swings from the kerb to the centre line: the Colfax-today block.
- Colfax's south kerb east of Grant (s 6490-6510) is the lidar's 14.75 m; area 12's automatic trace lies about 1.9 m
  further out, in a building's shadow. Area 12 is not reviewed.
- The mouths beside Kevin's own 11-30 runs (areas 2, 3, 6, 7, 11) were measured and are in the PR's table; they are not
  bridged here.

## Not done

- No sign faces or post heights (unchanged from the survey).
- No mouth geometry at junctions.
- The aerial reading was not improved past the point where it ceased to matter for the record.
- The 2020 aerial year was not used.

## Credits

The five JPEGs in `stills/` are crops of the DRAPP 2022 aerial (Denver Regional Aerial Photography Project, 2022, DRCOG), with the edges drawn on them by `widths.py`. Credit: "DRAPP 2022, DRCOG".
