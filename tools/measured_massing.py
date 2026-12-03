"""Measured massing: a building stood as its source measured it and nothing more (opt-in; first use Denver Grand Prix).

Kevin, 2026-12-02: "quality over speed, realism over creating things". tools/plan_buildings.py gives every footprint a roof
FORM and wall SKINS by its class, and marks them [invented]: a hip roof at 4:12 on a house, a 0.7 m parapet and tilt-up
concrete on a commercial block. A downtown planned that way would be 1,669 invented parapets on invented concrete. A blocks
group that says ``"measured": true`` (track.config.json scenery.bespoke.blocks) stands each row as:

    its footprint ring                the source's own polygon (a roofprint: one polygon per roof level)
    one flat roof at wall_h_m         the source's height over the building's own measured ground, ground_navd88_m; the
                                      roof stands at that ELEVATION (ground + height), whatever the built ground does
                                      under it, and the walls run down to the built ground on every side
    one neutral wall material         the owned plain concrete (NEUTRAL_*), which the track's texture_overrides must bind to
                                      the rows these walls ride: it says "not surveyed", not a facade
    its roof's colour class           white / tan / dark, the class the planner READ off the aerial inside the footprint

and refuses everything else: a skin, a parapet, a ridge, a rooftop unit, a class form. Nothing is coerced (a height of
true, "12" or a missing source is a refusal, never a guess), and every row must say where its numbers come from (``source``).

FLAT IS A MEASUREMENT TOO (2026-12-02, after PLAYBOX Codex's roof audit: of 874 audited Denver roof levels 606 measured flat
or low-slope, 268 did not, and 7 had a measured raised rim). A row says what its roof was MEASURED to be (``roof_form``) and
who measured it (``roof_form_source``); only "flat" is stood. And a row may carry a HOLD, the reason someone who measured it
would not stand it yet. A row is HELD when it names a ``hold``, when its ``roof_form`` is not "flat", or when it carries a
measured rim (``roof_rim_m`` over 0: this form builds no rim). A held row is NOT STOOD, and that is said, not hidden; it
stands only where the group's ``accept_holds`` names its key with the reason it is accepted anyway, and then it stands flat
at its height with that reason on record. An acceptance for a row that is not held is refused (a stale one hides nothing).

A HOLE IS HELD (2026-12-03). A source roofprint can have inner rings: a podium's cutout where its tower stands, a
courtyard, a light well. The author stands an OUTER ring only and would roof a hole over, so a row carries its source's
holes as data (``footprint_holes_lonlat``) and is HELD by them until the author can build one; a cutout that a tower's own
row fills is the kind of reason ``accept_holds`` is for.

WHAT A MEASURED BUILDING WEARS, AND FROM WHERE. Its walls and its collider ride the TILTUP rows and its roof the ROOFTOP row
of its colour class; the track's texture_overrides must bind every one of those rows to a named file (walls and collider:
the neutral concrete; a roof: its class's own diffuse, ROOF_DIFFUSE). The author refuses a row left to the engine's own
table: a build must take these textures from the files the track names (and its ship.json syncs in), or fail, never fall
back on whatever asset set the engine happens to hold.

THE ROWS ARE NOT THEIR OWN AUTHORITY (2026-12-03, after PLAYBOX Codex's Windows review of the first gate: a row whose
source id had been changed, a held row deleted from the file, a duplicated row and a missing collider each passed). A
measured group names its AUTHORITY: the buildings the block declares, and the tables its rows come from, each pinned by
sha256 in the config (``authority``, see AUTHORITY below). The expected rows are DERIVED here from those tables, joined
on roofprint key AND building id (expected_rows), and the rows file must be exactly that set: every roofprint of every
declared building, built or held, once, with the tables' own ids, footprint, height, ground and hold (compare_rows). The
author and the gate both refuse anything else, and the gate judges the built scene against the derived rows.

A ROW SAYS WHAT FRAME ITS FOOTPRINT IS IN (2026-12-03, after Denver's first roofprints turned out 1.12 m off the road:
they had been taken from DRCOG's map service as WGS 84, which the server reaches through a datum shift, while the road,
the aerial and the lidar are NAD83(2011) written as WGS 84). The gate compares the build with the rows, and both carry the
same longitude and latitude, so it cannot SEE a block that is off the road by one vector: every roof still covers its
outline. What it can do is refuse a row that does not say. ``footprint_lonlat`` is always in the TRACK frame (the one the
build's projection takes), and ``frame`` says how it is known to be:

    {"served_as": "track-frame", "how": "..."}                         fetched or measured in the track's own frame; how
    {"served_as": "drcog-map-service-wgs84", "shift_m": [east, north]} from a source known to be displaced (FRAME_DISPLACED),
                                                                       with the correction that was applied to put it there

A row with no frame, a frame this module does not know, or a displaced source with no correction recorded is refused, by
the author and by the gate. A measured group's rows take their frame from the cache table's rows (expected_rows), so it
cannot be written by hand either. The proof that a recorded correction is the right one is the source's own cross-check
(Denver: source/buildings/check_registration.py against natively fetched rings), not this module.

A PITCHED ROOF, WHERE ONE WAS MEASURED (2026-12-03, tools/measured_roofs.py). A row whose ``roof_form`` is "shed" or
"gable" and which carries ``roof_fit`` (the planes tools/lidar_roof_forms.py fitted to its roof points, heights over the
row's ``ground_navd88_m``, with ``wall_h_m`` the roof's lowest height over the ring) is not held for being pitched: it
stands as those planes, each a part of the source ring stood as the author's own "shed" row. A pitched form WITHOUT its
fitted planes, a hip, or any other word stays held as before. Absent ``roof_fit``, nothing here changes.

This module is pure Python (no bpy, no numpy): tools/author_bespoke_blend.py calls it for a measured group, and
tools/building_gate.py judges the built result against the same rows with it.

    row = {"key": "drcog190", "building": 173, "footprint_lonlat": [[lon, lat], ...], "wall_h_m": 16.76,
           "frame": {"served_as": "track-frame", "how": "DRCOG native EPSG:6428, no datum shift"},
           "ground_navd88_m": 1608.12, "roof": "tan", "source": "DRCOG Building Roofprints 2024, roofprint 190 ...",
           "roof_form": "flat", "roof_form_source": "roof audit ...: flat/low-slope, 1.5 deg; no continuous rim"}
    held = {..., "roof_form": "mixed/unresolved", "roof_form_source": "...", "hold": "roof form unresolved ..."}
    group = {"file": "...", "measured": true, "accept_holds": {"<key>": "<why it is stood anyway>"}}

How a row stands, in the author's own terms (no new placement code): form "flat", walls on the TILTUP row, and the
ledger-0083 pass-4b ``set_in`` placement, whose rule is exactly this one ("every height of the row is over its MEASURED low
ground, at that ground's own height; the walls run down to the real ground on every side"); past the built ground (a far
block) the ledger-0082 pass-3 ``roof_z_m`` placement, the roof at its measured elevation.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import measured_roofs as roofs   # the fitted planes a row may carry (pure Python too)

ROW = "TILTUP"                                   # the engine row a measured wall rides (BUILDING_TILTUP / FARBLOCK_TILTUP)
NEUTRAL_DIFFUSE = "concrete_plain_diffuse.jpg"   # tools/make_owned_surfaces.py, CC0, generated: plain cast concrete, no joints
NEUTRAL_NORMAL = "concrete_plain_normal.jpg"
ROOF_CLASSES = ("white", "tan", "dark")          # tools/plan_buildings.py's colour classes, read off the aerial
ROW_KEYS = ("key", "building", "footprint_lonlat", "footprint_holes_lonlat", "frame", "wall_h_m", "ground_navd88_m", "roof",
            "source", "roof_form", "roof_form_source", "roof_rim_m", "hold", "roof_fit")
FRAME_TRACK = "track-frame"                      # the source's coordinates are the track's own: no correction to record
FRAME_DISPLACED = {                              # sources known to be served in another frame: a row from one records its correction
    "drcog-map-service-wgs84": "DRCOG's map service returns WGS 84 through NAD83 to ITRF00 (epoch 1997.0), 0.866 m west and "
                               "0.713 m north of the NAD83(2011) frame the Denver road, aerial and lidar are in",
}
FRAME_KEYS = ("served_as", "how", "shift_m")
SHIFT_MAX_M = 5.0                                # [invented] a recorded correction past this is a mistake, not a datum registration
COLLIDER_ROW = "1WALL_TILTUP"                    # the row a measured building's collider rides (the author's Batcher)
COLLIDER_TRI_M = 8.0                             # tools/author_bespoke_blend.py COLLIDER_TRI_M: the longest ground-triangle edge a
                                                 # collider may stand over unless the group names its own collider_tri_m
ROOF_DIFFUSE = {"white": "roof_white_diffuse.jpg", "tan": "roof_tan_diffuse.jpg", "dark": "roof_dark_diffuse.jpg"}
FLAT = "flat"                                    # the measured roof form this module stands itself (a fitted pitch: measured_roofs)
GROUP_REFUSED = ("skin", "eave_overhang_m", "rake_m", "fascia_m", "base_grime_m", "rooftop_units", "post_collider",
                 "post_step_m", "canopy_roof")   # the ledger-0094 detail keys: each is a look, none is a measurement
H_MAX_M = 1000.0                                 # a height past this is a unit error (feet, millimetres), not a building


def _number(v):
    """a JSON number (int or float, finite), never a boolean or a string"""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_measured(group):
    """True when a blocks group asks for measured massing. Any value but JSON true is refused by check_group, not read as
    false: a group that names the key means it"""
    return isinstance(group, dict) and "measured" in group


def check_group(group):
    """refusals for a measured blocks group's own keys (empty = good)"""
    out = []
    if group.get("measured") is not True:
        out.append(f"\"measured\" must be true, not {group.get('measured')!r}")
    if not group.get("file"):
        out.append("a measured group names a file of rows (\"file\")")
    for k in GROUP_REFUSED:
        if k in group:
            out.append(f"\"{k}\" is a look, not a measurement: a measured group takes none")
    out += check_authority(group.get("authority"))
    acc = group.get("accept_holds")
    if acc is not None:
        if not isinstance(acc, dict):
            out.append("\"accept_holds\" is an object of row key -> the reason its hold is accepted")
        else:
            for k, why in acc.items():
                if not isinstance(why, str) or not why.strip():
                    out.append(f"accept_holds[{k!r}] gives no reason (a non-empty string): a hold is accepted for a reason or not at all")
    return out


def accepted(group):
    """{row key: reason} of a checked measured group"""
    acc = group.get("accept_holds")
    return dict(acc) if isinstance(acc, dict) else {}


def hold_of(row):
    """why a checked row (check_row's) is held, or None: its own hold, a roof not measured flat, a measured rim"""
    why = []
    if row.get("hold"):
        why.append(row["hold"])
    if row["roof_form"] != FLAT and not roofs.is_pitched(row):    # a checked pitched row carries its fitted planes
        why.append(f"its roof was measured {row['roof_form']!r}, not flat: stood flat, its walls would be taller than its eaves")
    if row.get("roof_rim_m"):
        why.append(f"a raised rim of {row['roof_rim_m']:g} m was measured, which this form does not build")
    if row.get("footprint_holes_lonlat"):
        n = len(row["footprint_holes_lonlat"])
        why.append(f"its source roofprint has {n} hole{'s' if n != 1 else ''} (a courtyard, a light well or a tower's cutout) "
                   "that the author cannot build yet: it stands an outer ring only and would roof the hole over")
    return "; ".join(why) or None


def check_frame(f):
    """why a row's ``frame`` is refused, or None. The footprint is in the track frame; the frame says how it is known to be"""
    known = f"{FRAME_TRACK!r}, or a displaced source with its correction: {', '.join(repr(k) for k in FRAME_DISPLACED)}"
    if not isinstance(f, dict):
        return ("no frame (what frame its footprint was served in, and the correction if that is not the track's: "
                f"\"frame\": {{\"served_as\": ...}}; {known})")
    extra = sorted(k for k in f if k not in FRAME_KEYS and not str(k).startswith("_"))
    if extra:
        return f"its frame carries {', '.join(extra)}: it takes {', '.join(FRAME_KEYS)}"
    s, how, shift = f.get("served_as"), f.get("how"), f.get("shift_m")
    if "how" in f and (not isinstance(how, str) or not how.strip()):
        return "its frame's how is not a statement (a non-empty string)"
    if s == FRAME_TRACK:
        if "shift_m" in f:
            return f"its frame says {FRAME_TRACK!r} and records a correction: a ring already in the track frame is not moved"
        if not how:
            return f"its frame says {FRAME_TRACK!r} and not how that is known (frame.how: the native fetch or the survey it came from)"
        return None
    if s in FRAME_DISPLACED:
        ok = (isinstance(shift, list) and len(shift) == 2 and all(_number(v) and math.isfinite(v) and abs(v) <= SHIFT_MAX_M for v in shift)
              and any(v != 0 for v in shift))
        if not ok:
            return (f"its footprint is from {s!r} ({FRAME_DISPLACED[s]}) and records no correction (frame.shift_m: [east, north] "
                    f"metres, not both 0, each within {SHIFT_MAX_M:g}: the move that put the ring in the track frame). As served "
                    "it stands off the road")
        return None
    return f"its frame's served_as is {s!r}: this module knows {known}"


def stale_acceptances(rows, group):
    """refusals for accept_holds entries that accept nothing: a key not in the file, or a row that is not held"""
    held = {r["key"] for r in rows if hold_of(r)}
    keys = {r["key"] for r in rows}
    return [f"accept_holds names {k!r}, " + ("which is not held" if k in keys else "which is not a row of this file")
            for k in sorted(accepted(group)) if k not in held]


def check_row(b):
    """(why, None) or (None, the row as the author's blocks body stands it, less the elevations it adds: see author_row).
    Strict: a wrong type is refused, never converted."""
    if not isinstance(b, dict):
        return f"a row is an object, not {type(b).__name__}", None
    key = b.get("key")
    if not isinstance(key, str) or not key.strip():
        return "a row needs a key (a non-empty string)", None
    extra = sorted(k for k in b if k not in ROW_KEYS and not str(k).startswith("_"))
    if extra:
        return (f"block {key}: {', '.join(extra)} — a measured row carries only {', '.join(ROW_KEYS)} "
                "(and _notes): no form, skin, parapet or ridge"), None
    src = b.get("source")
    if not isinstance(src, str) or not src.strip():
        return f"block {key}: no source (what measured this footprint and this height)", None
    ring = b.get("footprint_lonlat")
    if not isinstance(ring, list) or len(ring) < 3:
        return f"block {key}: footprint_lonlat is a list of at least 3 [lon, lat] points", None
    for p in ring:
        if (not isinstance(p, (list, tuple)) or len(p) != 2 or not _number(p[0]) or not _number(p[1])
                or not -180.0 <= p[0] <= 180.0 or not -90.0 <= p[1] <= 90.0):
            return f"block {key}: footprint point {p!r} is not [lon, lat] in degrees", None
    if abs(_shoelace(ring)) <= 0.0:
        return f"block {key}: its footprint has no area", None
    h = b.get("wall_h_m")
    if not _number(h) or not 0.0 < h <= H_MAX_M:
        return f"block {key}: wall_h_m {h!r} is not a height in metres (a number over 0, at most {H_MAX_M:g})", None
    g = b.get("ground_navd88_m")
    if not _number(g):
        return f"block {key}: ground_navd88_m {g!r} is not an elevation in metres (the source's ground under this building)", None
    roof = b.get("roof")
    if roof not in ROOF_CLASSES:
        return f"block {key}: roof {roof!r} is not one of {', '.join(ROOF_CLASSES)} (the colour class read off the aerial)", None
    bid = b.get("building")
    if bid is not None and (isinstance(bid, bool) or not isinstance(bid, (int, str))):
        return f"block {key}: building {bid!r} is not an id (an integer or a string)", None
    holes = b.get("footprint_holes_lonlat")
    if "footprint_holes_lonlat" in b:
        if not isinstance(holes, list) or not holes:
            return f"block {key}: footprint_holes_lonlat is a non-empty list of rings; leave the key out where the source has no hole", None
        for hole in holes:
            if (not isinstance(hole, list) or len(hole) < 3 or any(
                    not isinstance(q, (list, tuple)) or len(q) != 2 or not _number(q[0]) or not _number(q[1])
                    or not -180.0 <= q[0] <= 180.0 or not -90.0 <= q[1] <= 90.0 for q in hole) or abs(_shoelace(hole)) <= 0.0):
                return f"block {key}: a hole of its footprint is not a ring of at least 3 [lon, lat] points with an area", None
    form, form_src = b.get("roof_form"), b.get("roof_form_source")
    if not isinstance(form, str) or not form.strip():
        return f"block {key}: no roof_form (what its roof was MEASURED to be: \"flat\", or the measurer's own word for anything else)", None
    if not isinstance(form_src, str) or not form_src.strip():
        return f"block {key}: no roof_form_source (who measured its roof {form!r}, and how)", None
    rim = b.get("roof_rim_m")
    if rim is not None and (not _number(rim) or not 0.0 <= rim <= 10.0):
        return f"block {key}: roof_rim_m {rim!r} is not a measured rim in metres (a number from 0 to 10)", None
    hold = b.get("hold")
    if "hold" in b and (not isinstance(hold, str) or not hold.strip()):
        return f"block {key}: hold {hold!r} is not a reason (a non-empty string); leave the key out where nothing holds it", None
    why = check_frame(b.get("frame"))
    if why:
        return f"block {key}: {why}", None
    frame = {k: (list(v) if isinstance(v, list) else v) for k, v in b["frame"].items()}
    row = {"key": key, "footprint_lonlat": [[float(p[0]), float(p[1])] for p in ring], "wall_h_m": float(h), "frame": frame,
           "ground_navd88_m": float(g), "roof": roof, "source": src, "roof_form": form.strip(), "roof_form_source": form_src}
    if rim:
        row["roof_rim_m"] = float(rim)
    if hold:
        row["hold"] = hold
    if holes:
        row["footprint_holes_lonlat"] = [[[float(q[0]), float(q[1])] for q in hole] for hole in holes]
    if "roof_fit" in b:
        row["roof_fit"] = b["roof_fit"]
    # the roof's own check (measured_roofs), in a local frame about the footprint's first point: a row carrying fitted
    # planes must name a shed or a gable, and its numbers must be one fit's on this ring
    why_roof = roofs.check(row, to_xy({"lon": row["footprint_lonlat"][0][0], "lat": row["footprint_lonlat"][0][1]}))
    if why_roof:
        return why_roof, None
    return None, row


def author_row(b, elev0):
    """(why, None) or (None, the row tools/author_bespoke_blend.py's blocks body stands): flat, on the neutral row, its roof
    at ground_navd88_m + wall_h_m. ``elev0`` is the origin's elevation (centerline.local.json origin.elev_m): the scene's
    z = elevation - elev0. Whether the row may stand at all (hold_of, the group's accept_holds) is the caller's question,
    asked before this."""
    why, row = check_row(b)
    if why:
        return why, None
    for k in ("roof_form", "roof_form_source", "roof_rim_m", "hold", "footprint_holes_lonlat", "frame", "roof_fit"):   # judged here; not the author's keys
        row.pop(k, None)
    g = row.pop("ground_navd88_m")
    row.update({"form": "flat", "skin": ROW.lower(),
                "set_in": {"ground_navd88": g},                       # on the built ground: ledger 0083 pass 4b's placement
                "roof_z_m": g - float(elev0) + row["wall_h_m"]})      # past it (a far block): ledger 0082 pass 3's
    return None, row


def author_rows(b, origin):
    """(why, None) or (None, [the rows the author stands for one measured row]). ``origin`` is centerline.local.json's
    origin (lon, lat, elev_m). A flat row is the one row of author_row, unchanged; a row carrying a measured pitched roof
    is its planar parts (tools/measured_roofs.py), each the author's own "shed" row on a part of the source ring."""
    why, row = check_row(b)
    if why:
        return why, None
    why, base = author_row(b, origin.get("elev_m", 0.0))
    if why:
        return why, None
    if not roofs.is_pitched(row):
        return None, [base]
    m_lon, m_lat = meters_per_degree(origin["lat"])
    return roofs.author_rows(row, base, to_xy(origin), lambda q: (origin["lon"] + q[0] / m_lon, origin["lat"] + q[1] / m_lat))


def roof_z(b, elev0):
    """the elevation a checked row's roof stands at, in the scene's frame"""
    return float(b["ground_navd88_m"]) - float(elev0) + float(b["wall_h_m"])


def neutral_refusals(rows_used, overrides):
    """refusals where a row measured walls ride is not bound to the neutral material by the track's texture_overrides
    (keys upper-cased by the caller). The engine's own BUILDING_TILTUP is tilt-up concrete panels: unbound, measured massing
    would wear an invented facade."""
    out = []
    for row in sorted(rows_used):
        o = overrides.get(row) or {}
        d, n = _name(o.get("diffuse")), _name(o.get("normal"))
        if d != NEUTRAL_DIFFUSE or n != NEUTRAL_NORMAL:
            out.append(f"measured massing rides {row}, but texture_overrides[{row!r}] binds {d or 'nothing'} + {n or 'nothing'}, "
                       f"not the neutral {NEUTRAL_DIFFUSE} + {NEUTRAL_NORMAL}")
    return out


def roof_refusals(roof_rows, overrides):
    """refusals where a ROOFTOP row measured roofs ride ({"ROOFTOP_TAN", ...}) is not bound by the track's texture_overrides
    to its colour class's own diffuse (ROOF_DIFFUSE). The engine's table has the same file, but an engine checkout with a
    narrower asset set has no file to bind (PLAYBOX's first Windows pass, 2026-12-03): named by the track and synced in by
    its ship.json, a missing file stops the chain instead."""
    out = []
    for row in sorted(roof_rows):
        want = ROOF_DIFFUSE.get(row.split("_", 1)[-1].lower())
        got = _name((overrides.get(row) or {}).get("diffuse"))
        if want is None:
            out.append(f"measured roofs ride {row}, which is not a colour class this form knows ({', '.join(ROOF_CLASSES)})")
        elif got != want:
            out.append(f"measured roofs ride {row}, but texture_overrides[{row!r}] binds {got or 'nothing'}, not {want}: "
                       "the track names the file, so a build without it fails instead of falling back")
    return out


def _name(path):
    return str(path or "").replace("\\", "/").rsplit("/", 1)[-1]


# --- plane geometry, for the gate (pure) ------------------------------------------------------------------------------

def meters_per_degree(lat0):
    """(m per degree of longitude, of latitude) at lat0: scripts.geometry.projection._meters_per_degree's WGS84 series, the
    one the author stands footprints with (kept in step by tests/tools/test_measured_massing.py)"""
    phi = math.radians(lat0)
    m_lat = 111132.954 - 559.822 * math.cos(2 * phi) + 1.175 * math.cos(4 * phi)
    m_lon = 111412.84 * math.cos(phi) - 93.5 * math.cos(3 * phi) + 0.118 * math.cos(5 * phi)
    return m_lon, m_lat


def to_xy(origin):
    m_lon, m_lat = meters_per_degree(origin["lat"])
    return lambda p: ((p[0] - origin["lon"]) * m_lon, (p[1] - origin["lat"]) * m_lat)


def _shoelace(ring):
    return 0.5 * sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
                     for i in range(len(ring)))


def ring_area(ring):
    return abs(_shoelace(ring))


def _spans(ring, y):
    """the x-intervals a horizontal line at y crosses the inside of a ring on (even-odd), sorted"""
    xs = []
    n = len(ring)
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    xs.sort()
    return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]


def _merge(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _overlap(sa, sb):
    """total length two sorted, disjoint span lists share"""
    i = j = 0
    tot = 0.0
    while i < len(sa) and j < len(sb):
        lo, hi = max(sa[i][0], sb[j][0]), min(sa[i][1], sb[j][1])
        if hi > lo:
            tot += hi - lo
        if sa[i][1] < sb[j][1]:
            i += 1
        else:
            j += 1
    return tot


def overlap(ring, polys, step=0.05):
    """(area of ring, area of the union of polys, area they share), by scanlines every ``step`` m. ``polys`` is a list of
    rings (a built roof's triangles); their union is taken per line, so shared edges and overlaps count once."""
    ys = [p[1] for p in ring] + [p[1] for q in polys for p in q]
    if not ys:
        return 0.0, 0.0, 0.0
    y = min(ys) + step / 2
    top = max(ys)
    a = b = both = 0.0
    while y < top:
        sa = _merge(_spans(ring, y))
        sb = _merge([s for q in polys for s in _spans(q, y)])
        a += sum(h - l for l, h in sa)
        b += sum(h - l for l, h in sb)
        both += _overlap(sa, sb)
        y += step
    return a * step, b * step, both * step


def iou(ring, polys, step=0.05):
    """intersection over union of a source ring and a built roof (its triangles), 0..1"""
    a, b, both = overlap(ring, polys, step)
    union = a + b - both
    return both / union if union > 0 else 0.0


def arc_samples(ring, step):
    """points round a closed ring every ``step`` m of its length (ceil(perimeter / step) of them, evenly spaced)"""
    edges = [(a, b, math.dist(a, b)) for a, b in zip(ring, ring[1:] + ring[:1])]
    per = sum(e[2] for e in edges)
    n = max(1, math.ceil(per / step))
    out, i, acc = [], 0, 0.0
    for k in range(n):
        s = k * per / n
        while i < len(edges) - 1 and acc + edges[i][2] < s:
            acc += edges[i][2]
            i += 1
        a, b, d = edges[i]
        u = 0.0 if d <= 0 else min(1.0, (s - acc) / d)
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def in_ring(ring, x, y):
    inside = False
    n = len(ring)
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


# --- the authority: the tables the rows come from, pinned, and the set the block must hold (2026-12-03) ------------------
#
#   "authority": {
#     "buildings": [173, 96],                       every roofprint of each of these is expected, built or held
#     (each "sha256" is sha256_file's: the file's sha256 with CR LF read as LF, so it is the same on a Windows checkout)
#     "table": {"file": ..., "sha256": ..., "label": ...},   one row per roofprint: key, object_id, building_id, type,
#                                                    drcog_height_m (the source's height, m), ground_ft (its ground, whole
#                                                    feet), held (a reason or null), post_2020 (bool), lidar_verdict,
#                                                    lidar_2020 {p95_m, n_roof, ground_m}
#     "plan":  {"file": ..., "sha256": ...},         the planned rows: key -> footprint_lonlat, roof (the colour class)
#     "cache": {"file": ..., "sha256": ...},         the source footprints: key -> geom (the outer ring, which the plan's
#                                                    footprint must be), where the source has them holes (inner rings),
#                                                    and frame (what frame the ring was served in: check_frame)
#     "audit": {"file": ..., "sha256": ..., "label": ...}    {"rows": {key: {building_id, stereo_height_m, verdict,
#                                                    roof_form, dominant_slope_deg, plane_inlier_share,
#                                                    second_plane_slope_deg, second_plane_share, edge_rim, edge_rim_est_m,
#                                                    edge_sectors_usable, edge_sectors_raised, height_p10_m / _p50_m /
#                                                    _p95_m, ground_z_m, source_hold, hold_or_review}}}
#   }
#
#   (optional, both or neither) "roof_fits" and "roof_rule": the roof-form tables (tools/measured_roofs.py, at its end)
#
# The field names are the Denver building plan's and PLAYBOX Codex's roof audit's: the first tables of this kind, and so far
# the only ones. A second source with other names gets its own derivation beside this one, not a guess here.

AUTHORITY_TABLES = ("table", "plan", "cache", "audit")
AUTHORITY_ROOFS = ("roof_fits", "roof_rule")   # optional, both or neither (2026-12-03): the roof-form tables (measured_roofs)
AUDIT_FLAT = "flat/low-slope"            # the audit's word for a roof it measured flat
AUDIT_RIM = "supported raised rim"       # ... and for a rim it resolved
FT = 0.3048
RING_TOL_DEG = 1e-9                      # a footprint point equals the plan's within this (about 0.1 mm)
NUM_TOL = 1e-9


def sha256_file(path):
    """the pin of a table: the sha256 of its bytes with every CR LF read as LF. On a file with LF endings that is its
    plain sha256 (sha256sum gives the same); a Windows checkout of the same text file (.gitattributes: * text=auto) pins
    the same."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_authority(spec):
    """refusals for a measured group's ``authority`` (its shape only; the files are read by load_authority)"""
    if spec is None:
        return ["a measured group names its \"authority\": the buildings it declares and the pinned tables its rows come from"]
    if not isinstance(spec, dict):
        return ["\"authority\" is an object: buildings, table, plan, cache, audit"]
    out = []
    ids = spec.get("buildings")
    if (not isinstance(ids, list) or not ids
            or any(isinstance(i, bool) or not isinstance(i, int) for i in ids) or len(set(ids)) != len(ids)):
        out.append("authority.buildings is a non-empty list of distinct building ids (integers): the set the block must hold")
    for name in AUTHORITY_TABLES:
        tb = spec.get(name)
        if not isinstance(tb, dict) or not isinstance(tb.get("file"), str) or not tb["file"].strip():
            out.append(f"authority.{name} names a file")
            continue
        sha = tb.get("sha256")
        if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            out.append(f"authority.{name}.sha256 is the file's sha256 (64 lower-case hex digits): an unpinned table is not an authority")
    for name in ("table", "audit"):
        tb = spec.get(name)
        if isinstance(tb, dict) and (not isinstance(tb.get("label"), str) or not tb["label"].strip()):
            out.append(f"authority.{name}.label says whose table it is (it is written into every row's source line)")
    named = [n for n in AUTHORITY_ROOFS if n in spec]
    if named and len(named) != len(AUTHORITY_ROOFS):
        out.append("authority.roof_fits and authority.roof_rule are named together or not at all: the fitted roofs and the "
                   "rule that says which may be built are one authority")
    for name in named:
        tb = spec.get(name)
        if not isinstance(tb, dict) or not isinstance(tb.get("file"), str) or not tb["file"].strip():
            out.append(f"authority.{name} names a file")
            continue
        sha = tb.get("sha256")
        if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            out.append(f"authority.{name}.sha256 is the file's sha256 (64 lower-case hex digits): an unpinned table is not an authority")
    if "roof_fits" in named and isinstance(spec["roof_fits"], dict) and (
            not isinstance(spec["roof_fits"].get("label"), str) or not spec["roof_fits"]["label"].strip()):
        out.append("authority.roof_fits.label says whose roof-form tables they are (it is written into a row's lines)")
    extra = sorted(k for k in spec if k not in AUTHORITY_TABLES + AUTHORITY_ROOFS + ("buildings",) and not str(k).startswith("_"))
    if extra:
        out.append(f"authority carries {', '.join(extra)}: it takes buildings, table, plan, cache, audit, optionally roof_fits "
                   "with roof_rule (and _notes)")
    return out


def load_authority(proj, spec):
    """(tables, refusals): each pinned file read, its sha256 checked against the pin. ``proj`` is the folder the paths are
    relative to (the track's, or the workshop project the chain synced it into)."""
    proj, tables, out = Path(proj), {}, []
    for name in AUTHORITY_TABLES + tuple(n for n in AUTHORITY_ROOFS if n in spec):
        path = proj / spec[name]["file"]
        if not path.exists():
            out.append(f"authority.{name}: {spec[name]['file']} is not there")
            continue
        got = sha256_file(path)
        if got != spec[name]["sha256"]:
            out.append(f"authority.{name}: {spec[name]['file']} is not the pinned file (sha256 {got[:16]}..., pinned "
                       f"{spec[name]['sha256'][:16]}...): a table changes only together with its pin")
            continue
        tables[name] = json.loads(path.read_text(encoding="utf-8"))
    return tables, out


def _unique(rows, what, key=lambda r: r["key"]):
    """({key: row}, refusals for a key met twice)"""
    seen, out = {}, []
    for r in rows:
        k = key(r)
        if k in seen:
            out.append(f"{what}: {k!r} is there twice")
        seen[k] = r
    return seen, out


def expected_rows(proj, spec):
    """(rows, refusals): THE ROWS THE BLOCK MUST HOLD, derived from the pinned tables: every roofprint of every declared
    building, in the order the buildings are declared and by object id within one, joined to the plan and the audit on its
    key AND its building id. A join that does not hold is a refusal, never a row quietly made of half a match."""
    tables, out = load_authority(proj, spec)
    if out:
        return [], out
    table = tables["table"]
    plan, dup = _unique(tables["plan"], "authority.plan")
    out += dup
    _t, dup = _unique(table, "authority.table")
    out += dup
    cache, dup = _unique(tables["cache"], "authority.cache")
    out += dup
    audit = tables["audit"].get("rows") if isinstance(tables["audit"], dict) else None
    if not isinstance(audit, dict):
        return [], out + ["authority.audit holds no \"rows\" object"]
    t_label, a_label = spec["table"]["label"], spec["audit"]["label"]
    # the roof-form tables, where the group pins them (optional): each row's roof then has a second measurement behind it
    roof_fits = roof_rule = r_label = None
    if "roof_fits" in tables and "roof_rule" in tables:
        fits_doc, rule_doc = tables["roof_fits"], tables["roof_rule"]
        if not isinstance(fits_doc, dict) or not isinstance(fits_doc.get("buildings"), dict):
            return [], out + ["authority.roof_fits holds no \"buildings\" object"]
        if not isinstance(rule_doc, dict) or not isinstance(rule_doc.get("polygons"), list):
            return [], out + ["authority.roof_rule holds no \"polygons\" list"]
        if rule_doc.get("forms_table_sha256") != spec["roof_fits"]["sha256"]:
            return [], out + ["authority.roof_rule was not made from authority.roof_fits (its forms_table_sha256 is not that "
                              "file's pin): the rule and the fits it judges are one authority"]
        roof_fits, r_label = fits_doc["buildings"], spec["roof_fits"]["label"]
        roof_rule, dup = _unique(rule_doc["polygons"], "authority.roof_rule")
        out += dup
    rows = []
    for bid in spec["buildings"]:
        mine = sorted((t for t in table if t["building_id"] == bid), key=lambda t: t["object_id"])
        if not mine:
            out.append(f"building {bid}: no roofprint of it in authority.table")
        for t in mine:
            k = t["key"]
            p = plan.get(k)
            if p is None:
                out.append(f"{k} (building {bid}): no footprint for it in authority.plan, so it cannot be a row; a block that "
                           "declares this building cannot be stood as measured until it has one")
                continue
            crow = cache.get(k)
            if crow is None or not _same_ring(p["footprint_lonlat"], crow.get("geom")):
                out.append(f"{k} (building {bid}): authority.plan's footprint is not authority.cache's outer ring for it"
                           + (" (no cache row)" if crow is None else "") + ": the two do not join")
                continue
            a = audit.get(k)
            holds = []
            if t.get("held"):
                holds.append(f"{t_label}: {t['held']}")
            if t.get("post_2020"):
                holds.append(f"{t_label}: no roof stood there in the 2020 lidar")
            li = t.get("lidar_2020") or {}
            src = (f"{t_label}: roofprint {t['object_id']} of building {bid} ({t['type']}), "
                   f"{round(t['drcog_height_m'] / FT)} ft stereo height over the building's ground at {t['ground_ft']} ft; "
                   f"2020 USGS lidar, the plan's own check: {t['lidar_verdict']} (roof p95 {li.get('p95_m')} m over "
                   f"{li.get('n_roof')} returns, ground {li.get('ground_m')} m)")
            rim = None
            if a is None:
                holds.append(f"{a_label}: this polygon is not in it, so its roof form and rim are not measured")
                form, form_src = "unresolved", f"not in the {a_label}"
            else:
                if a.get("building_id") != bid:
                    out.append(f"{k}: authority.table has it in building {bid}, authority.audit in building "
                               f"{a.get('building_id')!r}: the two do not join")
                    continue
                if not _number(a.get("stereo_height_m")) or abs(a["stereo_height_m"] - t["drcog_height_m"]) > 0.005:
                    out.append(f"{k}: authority.table gives its height as {t['drcog_height_m']} m, authority.audit measured "
                               f"against {a.get('stereo_height_m')!r} m: the two do not join")
                    continue
                if a["verdict"] != "agree":
                    holds.append(f"{a_label}: height verdict {a['verdict']!r} (lidar p95 {a['height_p95_m']} m against "
                                 f"{a['stereo_height_m']} m)")
                for c in ("source_hold", "hold_or_review"):
                    if a.get(c):
                        holds.append(f"{a_label}: {a[c]}")
                form = FLAT if a["roof_form"] == AUDIT_FLAT else (a["roof_form"] or "unresolved")
                plane = (f"dominant plane {a['dominant_slope_deg']} deg holding {round(100 * a['plane_inlier_share'])} % of "
                         "the samples" if a.get("dominant_slope_deg") is not None else "no plane fitted")
                if a.get("second_plane_slope_deg") is not None:
                    plane += f", a second at {a['second_plane_slope_deg']} deg holding {round(100 * (a.get('second_plane_share') or 0))} %"
                form_src = (f"{a_label}, 2020 lidar: {a['roof_form'] or 'no form'}; {plane}; edge rim: {a['edge_rim']} "
                            f"({a['edge_sectors_raised']} of {a['edge_sectors_usable']} usable sectors raised); roof returns "
                            f"p10 / p50 / p95 {a['height_p10_m']} / {a['height_p50_m']} / {a['height_p95_m']} m over its ground ring")
                src += f"; {a_label}: {a['verdict']} (p95 {a['height_p95_m']} m over ground {a['ground_z_m']} m)"
                if a["edge_rim"] == AUDIT_RIM and a.get("edge_rim_est_m"):
                    rim = a["edge_rim_est_m"]
            row = {"key": k, "building": bid, "footprint_lonlat": p["footprint_lonlat"], "wall_h_m": t["drcog_height_m"],
                   "ground_navd88_m": round(t["ground_ft"] * FT, 2), "roof": p["roof"], "roof_form": form,
                   "roof_form_source": form_src, "source": src + "; roof colour class off the plan's aerial"}
            if "frame" in crow:                      # the frame is the cache's to say; a row without one is refused below
                row["frame"] = crow["frame"]
            if rim:
                row["roof_rim_m"] = rim
            if holds:
                row["hold"] = "; ".join(holds)
            if crow.get("holes"):
                row["footprint_holes_lonlat"] = crow["holes"]
            if roof_rule is not None:
                why_r, row = roofs.from_tables(row, roof_fits.get(k), roof_rule.get(k), r_label, audited=a is not None)
                if why_r:
                    out.append(why_r)
                    continue
            why, _r = check_row(row)
            if why:
                out.append(f"the tables give a row the rules refuse: {why}")
                continue
            rows.append(row)
    _e, dup = _unique(rows, "the declared buildings' roofprints")
    return rows, out + dup


def _same(a, b):
    if _number(a) and _number(b):
        return abs(a - b) <= NUM_TOL
    return a == b


def _same_ring(a, b):
    return (isinstance(a, list) and isinstance(b, list) and len(a) == len(b)
            and all(isinstance(p, (list, tuple)) and len(p) == 2 and _number(p[0]) and _number(p[1])
                    and abs(p[0] - q[0]) <= RING_TOL_DEG and abs(p[1] - q[1]) <= RING_TOL_DEG for p, q in zip(a, b)))


def compare_rows(raw, expected):
    """refusals where a rows file is not exactly the expected set: a key twice, a roofprint of a declared building absent
    (built or held, it must be there), a row no declared building has, or a row whose building, footprint, frame, height,
    ground, roof, form, rim, hold or source line is not the tables'. ``raw`` is the file as read; _notes are not compared."""
    out = []
    if not isinstance(raw, list):
        return ["the rows file is a list of rows"]
    seen = {}
    for r in raw:
        k = r.get("key") if isinstance(r, dict) else None
        if k in seen:
            out.append(f"row {k!r} is there twice: one roofprint is one row")
        elif isinstance(k, str):
            seen[k] = r
    want = {r["key"]: r for r in expected}
    for k, e in want.items():
        r = seen.get(k)
        if r is None:
            out.append(f"roofprint {k} of building {e['building']} is not in the rows: every roofprint of a declared building is "
                       "a row, built or held" + (f" (the tables hold it: {e['hold']})" if e.get("hold") else ""))
            continue
        if not _same(r.get("building"), e["building"]):
            out.append(f"row {k}: building {r.get('building')!r}, the tables say {e['building']}")
        if not _same_ring(r.get("footprint_lonlat"), e["footprint_lonlat"]):
            out.append(f"row {k}: its footprint is not the plan's ({len(r.get('footprint_lonlat') or [])} points against "
                       f"{len(e['footprint_lonlat'])}, or a point moved)")
        for f, what in (("wall_h_m", "height"), ("ground_navd88_m", "ground"), ("roof", "roof colour class"),
                        ("roof_form", "measured roof form"), ("roof_rim_m", "measured rim")):
            if not _same(r.get(f), e.get(f)):
                out.append(f"row {k}: its {what} is {r.get(f)!r}, the tables give {e.get(f)!r}")
        rh, eh = r.get("footprint_holes_lonlat"), e.get("footprint_holes_lonlat")
        if (rh is None) != (eh is None) or (eh is not None and (not isinstance(rh, list) or len(rh) != len(eh)
                                                               or not all(_same_ring(x, y) for x, y in zip(rh, eh)))):
            out.append(f"row {k}: its footprint's holes are not the source's ({0 if not isinstance(rh, list) else len(rh)} in the row, "
                       f"{0 if eh is None else len(eh)} in the tables): a hole is neither dropped nor redrawn in the rows")
        if r.get("frame") != e.get("frame"):
            out.append(f"row {k}: its frame is not the tables' (the row: {r.get('frame')!r}; the tables: {e.get('frame')!r}): what "
                       "frame a footprint is in is the source's to say, not the rows'")
        rf, ef = r.get("roof_fit"), e.get("roof_fit")
        if (rf is None) != (ef is None) or (ef is not None and (not isinstance(rf, dict) or sorted(rf) != sorted(ef) or not all(
                _same_ring([rf[f]], [ef[f]]) if f == "ref_lonlat" else _same(rf[f], ef[f]) for f in ef))):
            out.append(f"row {k}: its fitted roof (roof_fit) is not the roof-form tables': a fitted plane is neither dropped, "
                       "added nor retyped in the rows")
        if r.get("hold") != e.get("hold"):
            out.append(f"row {k}: its hold is not the tables' (the row: {r.get('hold')!r}; the tables: {e.get('hold')!r}): "
                       "a hold is neither dropped nor reworded in the rows")
        for f, what in (("source", "source line"), ("roof_form_source", "roof-form source line")):
            if r.get(f) != e[f]:
                out.append(f"row {k}: its {what} is not the tables' (ids, heights and verdicts are written there from the "
                           "pinned tables, never by hand)")
    for k, r in seen.items():
        if k not in want:
            out.append(f"row {k} (building {r.get('building')!r}) is not a roofprint of the declared buildings "
                       f"{sorted({e['building'] for e in expected})} in the pinned tables")
    return out
