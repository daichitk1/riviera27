"""樹木と街灯。LiDAR の樹冠の頂点に1本ずつ置き、色は航空写真から取る。街灯は道路に沿って並べる"""
import json, time, pickle
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
from geo_common import *
from pack import pack
T0 = time.time(); log = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
D = np.load(os.path.join(WORK, "dtm2.npy")); S = np.load(os.path.join(WORK, "dsm2.npy")); L = np.load(os.path.join(WORK, "land2.npy")); vis = np.load(os.path.join(WORK, "vis8.npy")); rd = np.load(os.path.join(WORK, "rd8.npy")); O = np.load(os.path.join(RAW, "ortho1.npy"), mmap_mode="r"); H, W2 = D.shape
im = Image.new("L", (W2, H), 0); dr = ImageDraw.Draw(im); bd = json.load(open(os.path.join(RAW, "bd_batiment.json"))); osm = json.load(open(os.path.join(WORK, "osm.json")))
px = lambda c: [((x - X0) / 2, (z - Z0) / 2) for x, z in (ll2xz(q[0], q[1]) for q in c)]
for f in bd:
    g = f["geometry"]
    for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]): dr.polygon(px(poly[0]), fill=1)
for w in osm["bldg"]:
    for r in w["r"]: dr.polygon(px(r[0] if isinstance(r[0][0], list) else r), fill=1)
B = ndi.binary_dilation(np.asarray(im).astype(bool), iterations=2); V = np.repeat(np.repeat(vis, 4, 0), 4, 1); V = np.pad(V, ((0, H - V.shape[0]), (0, W2 - V.shape[1]))).astype(bool); RD = np.pad(np.repeat(np.repeat(rd, 4, 0), 4, 1), ((0, H - rd.shape[0] * 4), (0, W2 - rd.shape[1] * 4)), mode="edge")
C = np.where(L & ~B, S - D, 0); C[C > 32] = 0; C = ndi.gaussian_filter(C, 0.7); log("樹冠高")
sel = np.zeros_like(L)
for lo, hi, r0, r1, k in ((0, 900, 2.6, 8, 3), (0, 900, 8, 40, 5), (900, 2300, 3, 8, 5), (900, 2300, 8, 40, 7), (2300, 9999, 4, 40, 9)):
    m = ndi.maximum_filter(C, size=k); sel |= (C == m) & (C > r0) & (C <= r1) & (RD >= lo) & (RD < hi) & V
j, i = np.nonzero(sel); h = C[j, i]; oc = np.stack([np.asarray(O[np.clip(j * 2 + a, 0, O.shape[0] - 1), np.clip(i * 2 + b, 0, O.shape[1] - 1)]).astype(float) for a in (0, 1) for b in (0, 1)]).mean(0); green = (oc[:, 1] > oc[:, 0] * 0.93) & (oc.max(1) < 200); j, i, h, oc = j[green], i[green], h[green], oc[green]; log("樹木", len(j))
rng = np.random.default_rng(11); n = len(j); u = rng.random(n); j2, i2 = np.clip(j, 3, H - 4), np.clip(i, 3, W2 - 4); ring = np.stack([C[j2 + a, i2 + b] for a, b in ((-2, 0), (2, 0), (0, -2), (0, 2))]).mean(0); slim = ring < 0.42 * h; low = (D[j, i] < 25) & (RD[j, i] < 1500); mc = (X0 + i * 2 > 3900)
ty = np.where(h < 5.2, np.where(u < .7, 5, 4), np.where(u < .46, 0, np.where(u < .72, 1, np.where(u < .84, 2, 4)))); ty = np.where(slim & (h > 7), np.where(low & (u < .6), 6, 3), ty); ty = np.where(low & mc & (u > .55) & (h > 4) & (h < 16), 6, ty); ty = np.where((h > 5) & (u > .955), 3, ty)
spread = np.where(RD[j, i] < 900, 1.0, np.where(RD[j, i] < 2300, 1.35, 1.8)); x, z = X0 + i * 2 + 1 + rng.uniform(-.8, .8, n), Z0 + j * 2 + 1 + rng.uniform(-.8, .8, n); y = D[j, i]
cell = (np.floor((z - Z0) / 256) * 64 + np.floor((x - X0) / 256)).astype(int); od = np.lexsort((x, cell)); x, z, y, h, ty, oc, spread, cell = [a[od] for a in (x, z, y, h, ty, oc, spread, cell)]
uc, st = np.unique(cell, return_index=True); log("種別", {int(k): int((ty == k).sum()) for k in np.unique(ty)}, "区画", len(uc))
pack(os.path.join(ASSETS, "world", "trees.png"), {"x": (np.round((x - X0) * 4).astype(np.uint16), 1), "z": (np.round((z - Z0) * 4).astype(np.uint16), 1), "y": (np.round((y + 10) * 20).astype(np.uint16), 1), "h": (np.round(h * 6).clip(0, 255).astype(np.uint8), 0), "t": (ty.astype(np.uint8), 0), "w": (np.round(spread * 100).astype(np.uint8), 0), "c": (np.clip(oc, 0, 255).astype(np.uint8), 0), "cell": (uc.astype(np.uint16), 1), "at": (st.astype(np.uint32), 1)}, {"x0": X0, "z0": Z0, "cs": 256, "n": len(x)})
# ---- 街灯 ----
P = []
def along(g, step, kind, h):
    c = np.array([ll2xz(q[0], q[1]) for q in g]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    if s[-1] < 12: return
    q = np.arange(rng.uniform(4, step), s[-1], step); P.extend((a, b, kind, h) for a, b in zip(np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])))
nat = {}
for f in json.load(open(os.path.join(RAW, "bd_route.json"))):
    p = f["properties"]; k = p.get("nature") or ""; nat[k] = nat.get(k, 0) + 1
    if str(p.get("position_par_rapport_au_sol", "0")).startswith("-") or k in ("Sentier", "Chemin", "Escalier", "Bac ou liaison maritime"): continue
    g = f["geometry"]; major = str(p.get("importance", "5")) in "123"
    for ln in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]): along(ln, 30 if major else 42, 1 if major else 0, 8 if major else 6)
for w in osm["road"]:
    t = w["t"]
    if t.get("tunnel") in ("yes", "building_passage") or t.get("lit") == "no" or t.get("highway") in ("steps", "path"): continue
    along(w["g"], 24, 0, 7)
P = np.array(P); jj, ii = ((P[:, 1] - Z0) / 2).astype(int), ((P[:, 0] - X0) / 2).astype(int); ok = (jj >= 0) & (jj < H) & (ii >= 0) & (ii < W2); P, jj, ii = P[ok], jj[ok], ii[ok]; ok = V[jj, ii] & L[jj, ii]; P, jj, ii = P[ok], jj[ok], ii[ok]; log("街灯", len(P), nat)
od = np.lexsort((P[:, 0], np.floor(P[:, 1] / 256))); P, jj, ii = P[od], jj[od], ii[od]
pack(os.path.join(ASSETS, "world", "lamps.png"), {"x": (np.round((P[:, 0] - X0) * 4).astype(np.uint16), 1), "z": (np.round((P[:, 1] - Z0) * 4).astype(np.uint16), 1), "y": (np.round((D[jj, ii] + P[:, 3] + 10) * 20).astype(np.uint16), 1), "k": (P[:, 2].astype(np.uint8), 0)}, {"x0": X0, "z0": Z0})
