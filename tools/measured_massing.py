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

A PITCHED ROOF, WHERE ONE WAS MEASURED (2026-12-03, tools/measured_roofs.py). A row whose ``roof_form`` is "shed" or
"gable" and which carries ``roof_fit`` (the planes tools/lidar_roof_forms.py fitted to its roof points, heights over the
row's ``ground_navd88_m``, with ``wall_h_m`` the roof's lowest height over the ring) is not held for being pitched: it
stands as those planes, each a part of the source ring stood as the author's own "shed" row. A pitched form WITHOUT its
fitted planes, a hip, or any other word stays held as before. Absent ``roof_fit``, nothing here changes.

This module is pure Python (no bpy, no numpy): tools/author_bespoke_blend.py calls it for a measured group, and
tools/building_gate.py judges the built result against the same rows with it.

    row = {"key": "drcog190", "building": 173, "footprint_lonlat": [[lon, lat], ...], "wall_h_m": 16.76,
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

import math

import measured_roofs as roofs   # the fitted planes a row may carry (pure Python too)

ROW = "TILTUP"                                   # the engine row a measured wall rides (BUILDING_TILTUP / FARBLOCK_TILTUP)
NEUTRAL_DIFFUSE = "concrete_plain_diffuse.jpg"   # tools/make_owned_surfaces.py, CC0, generated: plain cast concrete, no joints
NEUTRAL_NORMAL = "concrete_plain_normal.jpg"
ROOF_CLASSES = ("white", "tan", "dark")          # tools/plan_buildings.py's colour classes, read off the aerial
ROW_KEYS = ("key", "building", "footprint_lonlat", "wall_h_m", "ground_navd88_m", "roof", "source",
            "roof_form", "roof_form_source", "roof_rim_m", "hold", "roof_fit")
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
    return "; ".join(why) or None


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
    row = {"key": key, "footprint_lonlat": [[float(p[0]), float(p[1])] for p in ring], "wall_h_m": float(h),
           "ground_navd88_m": float(g), "roof": roof, "source": src, "roof_form": form.strip(), "roof_form_source": form_src}
    if rim:
        row["roof_rim_m"] = float(rim)
    if hold:
        row["hold"] = hold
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
    for k in ("roof_form", "roof_form_source", "roof_rim_m", "hold", "roof_fit"):   # judged before this; not the author's keys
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


def in_ring(ring, x, y):
    inside = False
    n = len(ring)
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside
