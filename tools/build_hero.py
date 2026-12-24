"""近くで見える名所の輪郭を書き出す。出力: web/assets/world/hero.json
岸壁と建物の輪郭は OpenStreetMap、フランス側の建物は BD TOPO、高さは IGN LiDAR HD の値を読んで hero.js の寸法に使った。"""
import json, os, pickle
import numpy as np
from shapely.geometry import Polygon, Point
from geo_common import *
B = []
for w in json.load(open(os.path.join(WORK, "osm.json")))["bldg"]:
    for r in w["r"]: ring = r[0] if isinstance(r[0][0], list) else r; B.append(Polygon([ll2xz(*c) for c in ring]).buffer(0))
for f in json.load(open(os.path.join(RAW, "bd_batiment.json"))):
    g = f["geometry"]
    for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]): B.append(Polygon([ll2xz(c[0], c[1]) for c in p[0]]).buffer(0))
def at(x, z, lo=0, hi=1e9): L = [b for b in B if lo < b.area < hi and b.distance(Point(x, z)) < 1.5]; return max(L, key=lambda b: b.area)
def out(p, tol=.35): p = max(getattr(p, "geoms", [p]), key=lambda q: q.area).simplify(tol); return [[round(float(x), 1), round(float(z), 1)] for x, z in np.array(p.exterior.coords)[:-1]]
S = {"museum": at(4474, -2855), "cathedral": at(4245, -2815), "fisher": at(4575, -2899), "jetty": at(4600, -3498), "ycm": at(4669, -3609), "lucciana": at(4803, -3553), "trophee": at(2562, -4418)}
D = [b for b in B if b.area > 60 and b.centroid.distance(Polygon([[4792, -3207], [4782, -3215], [4834, -3280], [4889, -3347], [5004, -3490], [4983, -3506], [4758, -3235]])) < 1]
o = {"foot": {k: out(v) for k, v in S.items()}, "skip": [out(b.buffer(1.2), .8) for b in D] + [out(b.buffer(1.2), .8) for b in S.values()]}
json.dump(o, open(os.path.join(ASSETS, "world", "hero.json"), "w"), separators=(",", ":")); print({k: len(v) for k, v in o["foot"].items()}, "除く輪郭", len(o["skip"]), os.path.getsize(os.path.join(ASSETS, "world", "hero.json")))
for k in ("jetty", "lucciana", "fisher", "ycm"): print(k, o["foot"][k])
