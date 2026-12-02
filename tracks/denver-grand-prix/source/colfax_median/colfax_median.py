"""Denver Grand Prix: Colfax's raised bus-lane medians, Sherman to Grant and Grant to Logan, as declared island centre lines.

    python3 colfax_median.py            # rewrites colfax_median.json beside this file from committed inputs only

Kevin, 2026-11-25: "Colfax today yes" (Colfax as it is now, with the bus lanes); 2026-11-27, asked whether the 6 ft median
is built raised: "raised"; asked which side of it the race takes: "the correct side of the street" (the lap runs west,
so the north side).

WHERE IT STANDS (source/survey/colfax_today/COLFAX-TODAY.md; the city's "E Colfax Ave BRT Proposed Improvements, 100%
Design, August 2024", Denver Roll 1 of 4, DOTI / Parsons; crops in source/survey/colfax_today/stills):
  - LATERAL: section A-A (cut between Sherman and Grant, labelled dimensions): north kerb to the median's north face 24 ft
    (7.32 m), the median 6 ft (1.83 m). The centre line therefore stands 27 ft (8.230 m) south of the north kerb. The north
    kerb is MEASURED (source/widths/widths.json, the 2020 lidar kerb step, 30 measured stations E 12-97): a Theil-Sen line
    N = SLOPE * E + ICEPT (residuals within 0.30 m except two driveway rows). The drawing's 19.51 m kerb to kerb is 0.73 m
    narrower than the measured 20.24 m, so the median is anchored on the north kerb (the race side) and the south side
    takes the difference [invented: which kerb to anchor on].
  - ALONG: the drawing's 6 ft band (bus-lane lines 108 px apart at the crop's 12.28 px/m, the teal median line between)
    runs from the Sherman stop bar (crop px 290, station 107+62) to px 975 (station 109+45); east of it the band narrows
    to two abutting bus lanes with a double line (90 px) toward Grant. Stations map to the local frame through the two
    junction centres (OSM: Sherman E 3.2, Grant E 112.0; drawing 107+18, 110+71): E = 3.2 + (station - 10718 ft) x
    108.8 / 353. Read off the crops by pixel, about +-1 m along.
  - The drawing draws the west part of the median line dashed (px 290-750, E 16.8-57.5) and the rest solid; its legend is
    not in the crop. Both carry the 6 ft band, so both are built raised [invented: what the dash means].
  - Height: none is published; the fleet's island rule (tools/median_island.py CURB_H 0.18 m) [invented].
GRANT TO LOGAN (second island, colfax_brt_grant_logan). Kevin, 2026-12-01 (iPad), verbatim: "Follow the photos: raised
kerb". He was answering: "Denver, Colfax from Grant to Logan: the newest street photos (June 2026, mid-construction) show
a narrow raised kerb down the middle, where the city's 2024 drawing shows only a painted double line. The lap's barrier
follows the drawing today. Which should the track follow?" A trial build put the kerb's east end inside turn 12 with a
3.4-6.2 m race lane at the Logan end; asked to choose between ending it 13 m short or painting it, he picked paint and then
said, in chat to Claude on the Mac, verbatim: "See why are you asking me questions like this? It's obvious I want
realism". So the kerb is built as photographed, full length, and the race corridor adapts to the street (turn 12's
built edge on the measured Colfax kerb, per-zone allowances in track.config.json race.corridor), not the reverse.
  - THE PHOTOS: Mapillary, one eastbound dashcam drive by aftcpics471 on 2026-06-14 (CC BY-SA 4.0, Mapillary Terms 3(b);
    image ids 4224213604498590, 2526193654548353, 986232201075472, 1683090899475968, 1567797421368702; the newest
    street-level source here). A narrow raised kerb runs down the middle from the Grant crosswalk to the Logan crosswalk,
    between the two centre lanes (the drawing's two bus-only lanes), bending north toward Logan as the drawing's median
    line does. The city's BRT page calls it a "curb median" (COLFAX-TODAY.md S2).
  - WIDTH: 0.6 m (GL_WIDTH_M), read by eye against the 12 ft lane at the same image row: 0.50-0.62 m footprint in
    photos 10 and 12 (a top about 0.35 m wide on sloped faces) [read by eye; no dimension is published].
  - LATERAL: the drawing's teal median line between the two bus lanes (crop blk_4_grant_logan, roll_plot_crops.py zoom
    2.6, 12.28 px/m), traced column by column (GL_TRACE, its y every 24 px), measured from the general lane's south line
    (fitted y = GL_REF_A + GL_REF_B x over 13 columns, residual within 1.1 px), plus that lane's 12 ft from the north
    kerb (section A-A's north travel lane, the block west; this block's lane widths are not dimensioned) [invented: the
    12 ft]. So 24 ft from the north kerb at the Logan end and 34 ft at the Grant end, where the westbound left-turn pocket
    opens beside the busway. On the measured 2020 kerbs that leaves the south side 7.3 m at Grant (two 12 ft lanes) and
    12.6 m at Logan (two lanes and the eastbound left-turn pocket), as the drawing lays out. The north kerb is MEASURED:
    a Theil-Sen line over this block's measured stations, as for the first island.
  - ALONG: the teal line from crop px 232 to 1276 (station = 10000 + (2270 + px / 2.6 - 754) / 1.44); stations map
    through the junction centres (OSM: Grant E 112.0, Logan E 218.4; drawing 110+71, 114+26 read off the crop's Logan
    crosswalks): E 125.1 to 208.6. The photos agree within their GPS (a few metres).
  - Height and section: the fleet's island rule, as the first island [invented]; as built against a June 2026 work zone
    (the kerb may yet change; nothing newer is on Mapillary).
NOT HERE: Sherman to Lincoln waits for the Colfax curb redo (the 2020 lidar measures a median there, against the
drawing's transition).
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACK = HERE.parents[1]
KERB_TO_CENTRE_M = (24 + 3) * 0.3048       # section A-A: 24 ft north kerb to the median face + half the 6 ft median
WIDTH_M = 6 * 0.3048                        # 1.829 m
FT_PER_STATION = 1.0
# [invented] the Grant (east) end stands this far short of the drawing's px 975 (E 73.2): with it there, the fleet's nose
# rule puts the closure's nose pin at the finished line's v26, where the street narrows to 16.2 m (the measured south kerb
# bulb at E 77-90) and the north lane is 5.23 m, under Kevin's 5.3 m; and the closure, held on the island's 9 m nose
# taper, bends at R 14.5 m (< the 20 m minimum). 2.2 m moves the nose one vertex west. Within the drawing's read accuracy
# (stations mapped through two junction centres, about +-5 m; the plan read by eye at 12.28 px/m; the design is marked
# preliminary). The Sherman end is where the drawing puts it.
GRANT_END_SHORT_M = 2.2

# Grant to Logan (the docstring's GRANT TO LOGAN)
GL_WIDTH_M = 0.6                            # the photos' kerb, read by eye (0.50-0.62 m) [read by eye]
GL_LANE_M = 12 * 0.3048                     # the general lane between the north kerb and the traced south line [invented: A-A's 12 ft]
GL_PX_PER_M = 12.28                         # the crop's scale (zoom 2.6 x 1.44 pt per ft)
GL_REF_A, GL_REF_B = 213.46, 0.00321        # the general lane's south line in the crop: y = A + B x (13 columns, within 1.1 px)
GL_GRANT_E, GL_GRANT_ST = 112.0, 11071.0    # OSM's Grant junction; the drawing's station (as the first island)
GL_LOGAN_E, GL_LOGAN_ST = 218.4, 11426.2    # OSM's Logan junction; the drawing's Logan centre (its two crosswalks, px 1296 / 1500)
# (crop px, the teal median line's y): running median of +-6 px columns, every 24 px from its first column to its last
GL_TRACE = [(232, 294.5), (256, 294.5), (280, 296.0), (304, 296.5), (328, 296.5), (352, 296.5), (376, 296.5), (400, 296.5),
            (424, 296.5), (448, 297.0), (472, 297.0), (496, 297.5), (520, 297.5), (544, 297.5), (568, 297.5), (592, 297.5),
            (616, 296.5), (640, 296.5), (664, 294.5), (688, 293.0), (712, 290.5), (736, 287.5), (760, 284.0), (784, 280.0),
            (808, 276.0), (832, 272.5), (856, 269.0), (880, 266.5), (904, 264.5), (928, 263.0), (952, 262.0), (976, 261.5),
            (1000, 261.5), (1024, 261.5), (1048, 262.0), (1072, 262.0), (1096, 262.0), (1120, 262.0), (1144, 262.0),
            (1168, 262.0), (1192, 262.0), (1216, 262.0), (1240, 262.0), (1264, 262.0), (1276, 262.5)]


def station_to_e(st_ft):
    return 3.2 + (st_ft - 10718.0) * 108.8 / 353.0


def gl_px_to_e(px):
    st = 10000.0 + (2270.0 + px / 2.6 - 754.0) / 1.44
    return GL_GRANT_E + (st - GL_GRANT_ST) * (GL_LOGAN_E - GL_GRANT_E) / (GL_LOGAN_ST - GL_GRANT_ST)


def north_kerb(w, keep):
    """Theil-Sen N = slope E + icept over the measured north-kerb (the lap's right) stations keep() admits"""
    rows = sorted((x["right"]["EN"][0], x["right"]["EN"][1]) for x in w if keep(x) and x["right"]["grade"] == "measured")
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(rows) for b in rows[i + 1:] if abs(b[0] - a[0]) > 5]
    slope = statistics.median(slopes)
    icept = statistics.median([n - slope * e for e, n in rows])
    resid = [n - (slope * e + icept) for e, n in rows]
    return slope, icept, rows, resid


def grant_logan(w):
    """the second island's centre points and its sources"""
    import math
    slope, icept, rows, resid = north_kerb(w, lambda x: x["s"] > 6400 and GL_GRANT_E <= x["line_EN"][0] <= GL_LOGAN_E)
    L = math.hypot(1.0, slope)
    sx, sz = slope / L, -1.0 / L
    pts = []
    for px, y in sorted(GL_TRACE, reverse=True):          # east to west, the lap's direction (as the first island's order
        e = gl_px_to_e(px)                                 # does not matter to tools/declared_medians.py)
        lat = GL_LANE_M + (y - (GL_REF_A + GL_REF_B * px)) / GL_PX_PER_M
        nk = slope * e + icept
        pts.append([round(e + sx * lat, 3), round(nk + sz * lat, 3)])
    pts.reverse()                                          # west to east, as the first island
    lats = [GL_LANE_M + (y - (GL_REF_A + GL_REF_B * px)) / GL_PX_PER_M for px, y in GL_TRACE]
    isl = {
        "name": "colfax_brt_grant_logan",
        "width_m": GL_WIDTH_M,
        "centre_EN": pts,
        "sources": {"kevin": "2026-12-01 (iPad): \"Follow the photos: raised kerb\"",
                    "photos": "Mapillary, aftcpics471, 2026-06-14 eastbound (CC BY-SA 4.0): images 4224213604498590, "
                              "2526193654548353, 986232201075472, 1683090899475968, 1567797421368702: a narrow raised kerb "
                              "down the middle from the Grant crosswalk to the Logan crosswalk",
                    "width": f"{GL_WIDTH_M} m, read by eye against the 12 ft lane at the same image row (0.50-0.62 m)",
                    "lateral": f"DOTI 100% design Aug 2024, Roll 1 of 4, crop blk_4_grant_logan: the teal median line between "
                               f"the two bus lanes, traced every 24 px, from the general lane's south line + 12 ft: "
                               f"{min(lats):.2f} to {max(lats):.2f} m south of the north kerb",
                    "north_kerb": f"source/widths/widths.json, {len(rows)} measured stations, Theil-Sen N = {slope:.5f} E "
                                  f"+ {icept:.3f}, residual p50 {statistics.median(abs(r) for r in resid):.2f} m",
                    "along": f"the teal line, crop px 232-1276, through Grant (E {GL_GRANT_E}, 110+71) and Logan "
                             f"(E {GL_LOGAN_E}, 114+26): E {gl_px_to_e(232):.1f} to {gl_px_to_e(1276):.1f}",
                    "invented": ["the general lane 12 ft (section A-A's, the block west)",
                                 "the width read by eye off dashcam photos",
                                 "curb height 0.18 m and the concrete top (the fleet's island rule)",
                                 "as photographed in a June 2026 work zone (nothing newer on Mapillary)"]},
    }
    return isl, slope, icept


def main():
    w = json.loads((TRACK / "source" / "widths" / "widths.json").read_text(encoding="utf-8"))["stations"]
    slope, icept, rows, resid = north_kerb(w, lambda x: (x["s"] > 6400 or x["s"] < 30) and 3.2 <= x["line_EN"][0] <= 112.0)
    gl, gslope, gicept = grant_logan(w)
    e0, e1 = station_to_e(10762.0), station_to_e(10945.0) - GRANT_END_SHORT_M
    import math
    L = math.hypot(1.0, slope)
    sx, sz = slope / L, -1.0 / L                 # unit normal toward the south (the kerb line's right side going east)
    pts = []
    n_pts = int(round(e1 - e0)) + 1
    for q in range(n_pts):
        e = e0 + (e1 - e0) * q / (n_pts - 1)
        nk = slope * e + icept
        pts.append([round(e + sx * KERB_TO_CENTRE_M, 3), round(nk + sz * KERB_TO_CENTRE_M, 3)])
    out = {
        "_doc": "Colfax's raised bus-lane medians, Sherman to Grant and Grant to Logan: their centre lines in the lap's local frame (E, N metres; "
                "origin -104.9849, 39.7401 as source/widths/widths.json) and widths. Written by colfax_median.py; read "
                "by tools/declared_medians.py (track.config.json route.declared_medians).",
        "islands": [{
            "name": "colfax_brt_sherman_grant",
            "width_m": round(WIDTH_M, 3),
            "centre_EN": pts,
            "sources": {"lateral": "DOTI 100% design Aug 2024, section A-A: north kerb to median face 24 ft, median 6 ft",
                        "north_kerb": f"source/widths/widths.json, {len(rows)} measured stations, Theil-Sen N = {slope:.5f} E "
                                      f"+ {icept:.3f}, residual p50 {statistics.median(abs(r) for r in resid):.2f} m",
                        "along": "DOTI 100% design Aug 2024, Denver Roll 1 of 4: the 6 ft band from station 107+62 to "
                                 "109+45 (crop px 290-975), E = 3.2 + (station - 10718) x 108.8 / 353",
                        "invented": ["anchored on the north kerb (the drawing is 0.73 m narrower kerb to kerb than measured)",
                                     "the dashed west part (E 16.8-57.5) built raised like the solid part",
                                     f"the Grant end {GRANT_END_SHORT_M} m short of the drawing (E 73.2), so the closure's nose "
                                     f"pin and bend meet the race corridor's rules (colfax_median.py)",
                                     "curb height 0.18 m and the concrete top (the fleet's island rule)",
                                     "as built against the 2024 design; the June 2026 photos (Mapillary, aftcpics471) show it raised "
                                     "and kerbed, mid-construction"]},
        }, gl],
    }
    (HERE / "colfax_median.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"colfax_median: {len(pts)} points, E {e0:.1f} -> {e1:.1f}, north kerb N = {slope:.5f} E + {icept:.3f}")
    c = gl["centre_EN"]
    print(f"colfax_median: grant_logan {len(c)} points, E {c[0][0]:.1f} -> {c[-1][0]:.1f}, north kerb N = {gslope:.5f} E + {gicept:.3f}")


if __name__ == "__main__":
    main()
