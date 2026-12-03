"""Two non-Blender previews of the planned buildings (PIL only, no game, no Blender): a plan over the 2023 NAIP coloured by the
2020 lidar's verdict (does each footprint sit on its roof in the photograph?), and an oblique massing view of the planned
heights from the south-west, the lap drawn in.

    python -I tracks/denver-grand-prix/source/buildings/preview_buildings.py <track-dir> <plan.json> <out-dir> [<BUILDING_ROOFPRINTS.geojson>]

The roofprint file is optional: with it the held polygons (which the cache leaves out) are drawn in red on the plan.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
track, plan_file, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
plan = json.loads(plan_file.read_text())
rows = json.loads((track / plan["out"]).read_text())
table = {r["key"]: r for r in json.loads((track / "source/buildings/drcog.table.json").read_text())}
held = {h["key"] for h in json.loads((track / "source/buildings/drcog.held.json").read_text())}
lap = json.loads((track / "data/gate_centerline.json").read_text())["points_xyz_m"]
LON0, LAT0 = -104.9849, 39.7401
MLAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
MLON = 111412.84 * math.cos(math.radians(LAT0))
COL = {"agree": (60, 220, 90), "uncovered": (150, 150, 150), "lidar_high": (240, 200, 40), "lidar_low": (240, 120, 30),
       "no_roof_2020": (230, 40, 200)}

# 1. plan over the NAIP (half resolution: 0.6 m/px)
img = Image.open(track / plan["image"]).convert("RGB")      # an absolute path in the plan still wins
W, S, E, N = plan["bbox_lonlat"]
sc = 0.5
img = img.resize((int(img.width * sc), int(img.height * sc)))
px = lambda lon, lat: ((lon - W) / (E - W) * img.width, (N - lat) / (N - S) * img.height)
d = ImageDraw.Draw(img, "RGBA")
for r in rows:
    v = table[r["key"]]["lidar_verdict"]
    c = COL[v]
    d.polygon([px(*p) for p in r["footprint_lonlat"]], outline=c + (255,), fill=c + (40,))
if len(sys.argv) > 4:
    g = json.loads(Path(sys.argv[4]).read_text())
    for f in g["features"]:
        if f"drcog{f['properties']['OBJECTID']}" in held:
            d.polygon([px(x, y) for x, y, *_ in f["geometry"]["coordinates"][0]], outline=(255, 40, 40, 255), fill=(255, 40, 40, 70))
ll = [(LON0 + p[0] / MLON, LAT0 + p[2] / MLAT) for p in lap]
d.line([px(*p) for p in ll], fill=(40, 160, 255, 255), width=3)
img.save(out / "plan_over_naip.jpg", quality=88)

# 2. oblique massing, from the south-west (azimuth 225 deg looking NE), 35 deg down
az, el = math.radians(45.0), math.radians(35.0)
def proj(e, n, z):
    # rotate so the view direction (NE) is +y, then tilt
    x = e * math.cos(az) - n * math.sin(az)
    y = e * math.sin(az) + n * math.cos(az)
    return x, -(y * math.sin(el) + z * math.cos(el)), y      # screen x, screen y, depth
faces = []
for r in rows:
    pts = [((lon - LON0) * MLON, (lat - LAT0) * MLAT) for lon, lat in r["footprint_lonlat"]]
    h = r["wall_h_m"] + (0.7 if r["form"] == "flat_parapet" else 0)
    shade = {"commercial": (175, 170, 160), "apartments": (190, 165, 140), "industrial": (150, 150, 155),
             "house": (200, 185, 160), "shed": (165, 160, 150)}[r["class"]]
    if table[r["key"]]["post_2020"]:
        shade = (205, 120, 190)
    for (e0, n0), (e1, n1) in zip(pts, pts[1:] + pts[:1]):
        nx, ny = n1 - n0, -(e1 - e0)
        lit = 0.55 + 0.45 * max(0.0, (nx * -0.6 + ny * -0.8) / (math.hypot(nx, ny) + 1e-9))
        q = [proj(e0, n0, 0), proj(e1, n1, 0), proj(e1, n1, h), proj(e0, n0, h)]
        faces.append((sum(p[2] for p in q) / 4, [p[:2] for p in q], tuple(int(c * lit) for c in shade)))
    top = [proj(e, n, h) for e, n in pts]
    faces.append((sum(p[2] for p in top) / len(top) - 0.01, [p[:2] for p in top], tuple(min(255, int(c * 1.08)) for c in shade)))
xs = [p[0] for f in faces for p in f[1]]
ys = [p[1] for f in faces for p in f[1]]
Wd = 4000
k = Wd / (max(xs) - min(xs))
Hd = int((max(ys) - min(ys)) * k) + 20
canvas = Image.new("RGB", (Wd, Hd), (225, 232, 240))
d2 = ImageDraw.Draw(canvas)
mx, my = min(xs), min(ys)
tx = lambda p: ((p[0] - mx) * k, (p[1] - my) * k + 10)
lapp = [tx(proj(p[0], p[2], 0)[:2]) for p in lap]
d2.line(lapp, fill=(40, 120, 230), width=4)
for depth, poly, c in sorted(faces, key=lambda f: -f[0]):
    d2.polygon([tx(p) for p in poly], fill=c, outline=(90, 90, 95))
canvas.save(out / "massing_from_sw.jpg", quality=88)
print("wrote", out / "plan_over_naip.jpg", out / "massing_from_sw.jpg")
