"""建物。BD TOPO(フランス)と OSM(モナコ)の輪郭に、LiDAR の高さを与える。塔と基壇のように高さが違う部分は分けて積む"""
import json, time, pickle
import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import Polygon, shape as shp, MultiPolygon
from shapely.ops import unary_union
from PIL import Image, ImageDraw
from rasterio import features
from geo_common import *
from pack import pack
T0 = time.time(); log = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
D = np.load(os.path.join(WORK, "dtm2.npy"), mmap_mode="r"); S = np.load(os.path.join(WORK, "dsm2.npy"), mmap_mode="r"); O = np.load(os.path.join(RAW, "ortho1.npy"), mmap_mode="r"); vis = np.load(os.path.join(WORK, "vis8.npy")); rd = np.load(os.path.join(WORK, "rd8.npy"))
tiles = json.load(open(os.path.join(WORK, "tiles.json"))); TS = 1024; tid = {(t[0], t[1]): k for k, t in enumerate(tiles)}
src = []
for f in json.load(open(os.path.join(RAW, "bd_batiment.json"))):
    p = f["properties"]; g = f["geometry"]
    for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]): src.append(([ll2xz(c[0], c[1]) for c in poly[0]], [[ll2xz(c[0], c[1]) for c in r] for r in poly[1:]], p.get("hauteur"), p.get("nature") or "", p.get("usage_1") or "", 0, ""))
for w in json.load(open(os.path.join(WORK, "osm.json")))["bldg"]:
    t = w["t"]
    if t.get("building") in ("no", "roof") and "name" not in t: continue
    lv = t.get("building:levels", ""); lv = float(lv) * 3.2 if lv.replace(".", "").isdigit() else None
    for r in w["r"]:
        rings = r if isinstance(r[0][0], list) else [r]; src.append(([ll2xz(*c) for c in rings[0]], [[ll2xz(*c) for c in q] for q in rings[1:]], lv, t.get("building", ""), t.get("amenity", "") + t.get("tourism", ""), 1, t.get("name", "")))
log("輪郭", len(src))
OLD = [(*ll2xz(7.3118, 43.7045), 190), (*ll2xz(7.4245, 43.7305), 330), (*ll2xz(7.3617, 43.7280), 130), (*ll2xz(7.4640, 43.7650), 170), (*ll2xz(7.4012, 43.7455), 170)]      # 旧市街: ヴィルフランシュ、モナコ、エズ、ロクブリュンヌ、ラ・テュルビー
BELLE = [(*ll2xz(7.4283, 43.7395), 330), (*ll2xz(7.3320, 43.7070), 420)]
def ring(p, tol):
    q = p.simplify(tol) if tol else p; c = np.array(q.exterior.coords)[:-1]
    if q.exterior.is_ccw: c = c[::-1]
    return c
BP, BN, BI, stat = [], [], [], {}
def add(poly, base, top, col, style, flag, seed, tk, d):
    tol = 0.35 if d < 1200 else 0.8 if d < 3000 else 1.5
    for g in getattr(poly, "geoms", [poly]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 12: continue
        hip = 0
        if flag & 1 and g.area < 900:
            m = g.minimum_rotated_rectangle
            if m.geom_type == "Polygon" and m.area > 0 and g.area / m.area > 0.80: g = m; hip = 2
        c = ring(g, 0 if hip else tol)
        if len(c) < 3 or len(c) > 250: continue
        t = tiles[tk]; x0, z0 = X0 + t[0] * TS, Z0 + t[1] * TS; BP.append(np.stack([np.round((c[:, 0] - x0 + 300) * 35), np.round((c[:, 1] - z0 + 300) * 35)], 1).clip(0, 65535).astype(np.uint16))
        BN.append(len(c)); BI.append((tk, base, top, *col, style, (flag & 1) | hip, seed)); stat[style] = stat.get(style, 0) + 1
rng = np.random.default_rng(7)
for ext, holes, hb, nat, use, mc, name in src:
    if len(ext) < 4: continue
    a = np.array(ext); x0, z0, x1, z1 = a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()
    j8, i8 = int(((z0 + z1) / 2 - Z0) / 8), int(((x0 + x1) / 2 - X0) / 8)
    if not (1 <= j8 < vis.shape[0] - 1 and 1 <= i8 < vis.shape[1] - 1): continue
    ja, jb, ia, ib = int((z0 - Z0) / 8), int((z1 - Z0) / 8) + 1, int((x0 - X0) / 8), int((x1 - X0) / 8) + 1
    if not vis[max(0, ja):jb, max(0, ia):ib].any(): continue
    d = float(rd[j8, i8]); p = Polygon(ext, holes).buffer(0); ar = p.area
    if ar < (14 if d < 2500 else 30): continue
    tk = tid.get((int(((x0 + x1) / 2 - X0) // TS), int(((z0 + z1) / 2 - Z0) // TS)))
    if tk is None: continue
    bi, bj = int((x0 - X0) / 2) - 1, int((z0 - Z0) / 2) - 1; bw, bh = int((x1 - x0) / 2) + 4, int((z1 - z0) / 2) + 4
    if bi < 0 or bj < 0 or bi + bw >= D.shape[1] or bj + bh >= D.shape[0]: continue
    im = Image.new("L", (bw, bh), 0); dr = ImageDraw.Draw(im); dr.polygon([((x - X0) / 2 - bi, (z - Z0) / 2 - bj) for x, z in ext], fill=1)
    for r in holes: dr.polygon([((x - X0) / 2 - bi, (z - Z0) / 2 - bj) for x, z in r], fill=0)
    M = np.asarray(im).astype(bool); s = np.asarray(S[bj:bj + bh, bi:bi + bw]); g = np.asarray(D[bj:bj + bh, bi:bi + bw]); Mi = ndi.binary_erosion(M); Mi = Mi if Mi.sum() >= 4 else M
    ex = np.clip(((a[:, 0] - X0) / 2).astype(int), 0, D.shape[1] - 1), np.clip(((a[:, 1] - Z0) / 2).astype(int), 0, D.shape[0] - 1); base = float(np.min(D[ex[1], ex[0]])); gm = float(np.median(g[M])) if M.any() else base
    hh = s[Mi] if Mi.any() else np.array([gm + (hb or 6)]); top = float(np.percentile(hh, 60)); 
    if top - gm < 2.2: top = gm + (hb or 0)
    if top - gm < 2.2: continue
    if hb and not mc and ar < 60: top = gm + hb
    oi, oj = int(x0 - X0), int(z0 - Z0); oc = np.asarray(O[oj:oj + int(z1 - z0) + 1, oi:oi + int(x1 - x0) + 1]).reshape(-1, 3)
    k = np.asarray(im.resize((max(1, int(x1 - x0) + 1), max(1, int(z1 - z0) + 1)))).ravel()[:len(oc)] > 0 if len(oc) else []
    col = np.median(oc[k], 0) if len(oc) and np.sum(k) > 3 else np.array([170, 150, 135.0]); red = col[0] > 1.10 * col[1] and col[0] > 1.28 * col[2]; col = np.clip(col * 1.05, 40, 245).astype(int)
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2; h = top - gm; old = any(np.hypot(xm - a_, zm - b_) < r_ for a_, b_, r_ in OLD); be = any(np.hypot(xm - a_, zm - b_) < r_ for a_, b_, r_ in BELLE)
    if nat in ("Eglise", "Chapelle", "church", "cathedral", "chapel") or use == "Religieux": st = 6
    elif nat in ("Château", "Fort, blockhaus", "Tour, donjon", "castle", "fort") or "Fort" in name or "Palais Princier" in name: st = 7
    elif nat.startswith("Industriel") or nat in ("Silo", "Serre", "industrial", "warehouse", "greenhouse", "parking", "garage"): st = 5
    elif old and h < 24: st = 0
    elif h > 32: st = 3
    elif be and h > 9 and rng.random() < .75: st = 1
    elif ar < 330 and h < 13.5: st = 4
    elif h > 9 and rng.random() < (.16 if mc else .10): st = 1
    else: st = 2
    seed = int(rng.integers(0, 256)); hv = np.sort(hh); blocks = [(p, base, top)]
    if ar > 260 and d < 3600 and len(hv) > 40 and hv[int(len(hv) * .93)] - hv[int(len(hv) * .12)] > 7:
        q = np.linspace(hv[int(len(hv) * .05)], hv[int(len(hv) * .97)], 24)[1:-1]; w = [(hv < t).mean() * (hv >= t).mean() * (hv[hv < t].mean() - hv[hv >= t].mean()) ** 2 if (hv < t).any() and (hv >= t).any() else 0 for t in q]; t = q[int(np.argmax(w))]
        up = ndi.binary_opening((s > t) & M, iterations=1); lo = hv[hv < t]; hi = hv[hv >= t]
        if up.sum() * 4 > 45 and len(lo) > 8 and np.median(hi) - np.median(lo) > 5:
            polys = [shp(q_) for q_, v in features.shapes(up.astype(np.uint8), mask=up) if v]; U = unary_union([Polygon([(X0 + (bi + x) * 2, Z0 + (bj + y) * 2) for x, y in pp.exterior.coords]) for pp in polys if pp.area * 4 > 45]).simplify(1.9)
            U = U.intersection(p.buffer(0.3))
            if not U.is_empty and U.area > 45: L0 = max(float(np.median(lo)), gm + 3); blocks = [(p, base, L0), (U, L0 - 0.5, float(np.percentile(hi, 65)))]
    for pp, b0, t0 in blocks: add(pp, b0 - 0.4, t0, col, st if t0 - gm <= 32 or st in (6, 7) else 3, int(red and t0 - gm < 26), seed, tk, d)
I = np.array(BI, dtype=np.float64); od = np.argsort(I[:, 0], kind="stable"); BP = [BP[k] for k in od]; BN = np.array(BN)[od]; I = I[od]
log("建物ブロック", len(BN), "頂点", BN.sum(), "種別", dict(sorted(stat.items())))
pack(os.path.join(ASSETS, "world", "buildings.png"), {"n": (BN.astype(np.uint8), 0), "t": (I[:, 0].astype(np.uint8), 1), "p": (np.concatenate(BP), 1), "b": (np.round((I[:, 1] + 20) * 20).astype(np.uint16), 0), "h": (np.round((I[:, 2] - I[:, 1]) * 20).clip(0, 65535).astype(np.uint16), 0), "c": (I[:, 3:6].astype(np.uint8), 0), "s": (I[:, 6].astype(np.uint8), 0), "f": (I[:, 7].astype(np.uint8), 0), "r": (I[:, 8].astype(np.uint8), 0)}, {"sp": 1 / 35, "op": -300, "sy": 1 / 20, "oy": -20})
