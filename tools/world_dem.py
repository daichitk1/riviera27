"""地形の統合と、航路から見える範囲(可視域)の計算。
出力: data/work/dtm2.npy(2m, 地面), dsm2.npy(2m, 建物・樹木込み), vis8.npy(8m, 見える=1), rd8.npy(8m, 航路からの距離)
"""
import json, pickle, time
import numpy as np
from scipy import ndimage as ndi
from shapely import contains_xy, prepared
from PIL import Image, ImageDraw
from geo_common import *
T0 = time.time(); log = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
mnt = np.load(os.path.join(RAW, "mnt2.npy")); mns = np.load(os.path.join(RAW, "mns2.npy")); rge = np.load(os.path.join(RAW, "rge4.npy"))
H, W2 = mnt.shape
r2 = np.repeat(np.repeat(rge, 2, 0), 2, 1)[:H, :W2]
miss = ~np.isfinite(mnt); mnt[miss] = r2[miss]; miss = ~np.isfinite(mnt)
# 陸のうち穴になっている所は近傍で埋める
land = pickle.load(open(os.path.join(WORK, "land.pkl"), "rb"))["land"]
im = Image.new("L", (W2, H), 0); d = ImageDraw.Draw(im)
for g in getattr(land, "geoms", [land]):
    d.polygon([((x - X0) / 2, (z - Z0) / 2) for x, z in g.exterior.coords], fill=1)
    for r in g.interiors: d.polygon([((x - X0) / 2, (z - Z0) / 2) for x, z in r.coords], fill=0)
L = np.asarray(im).astype(bool); log("陸", L.mean().round(3), "陸の欠測", (L & miss).sum())
if (L & miss).any():
    j, i = ndi.distance_transform_edt(miss, return_distances=False, return_indices=True); mnt = np.where(miss, mnt[j, i], mnt)
mnt = np.where(np.isfinite(mnt), mnt, 0).astype(np.float32)
mns = np.where(np.isfinite(mns), mns, mnt); mns = np.maximum(mns, mnt).astype(np.float32); mns[~L] = np.maximum(0, np.where(mns[~L] > 40, 0, mns[~L]))
np.save(os.path.join(WORK, "dtm2.npy"), mnt); np.save(os.path.join(WORK, "dsm2.npy"), mns); np.save(os.path.join(WORK, "land2.npy"), L)
log("dtm/dsm", mnt.shape, mnt[L].max(), mns[L].max())
# 8m の最大値
h8, w8 = H // 4, W2 // 4; S8 = mns[:h8 * 4, :w8 * 4].reshape(h8, 4, w8, 4).max((1, 3)); L8 = L[:h8 * 4, :w8 * 4].reshape(h8, 4, w8, 4).any((1, 3))
lay = json.load(open(os.path.join(WORK, "layout.json"))); R = np.array([[p[0], p[1]] for p in lay["route"]])
sea = ~L8; far = ndi.distance_transform_edt(sea) * 8
m = np.ones((h8, w8), bool); ij = np.stack([(R[:, 1] - Z0) / 8, (R[:, 0] - X0) / 8], 1).astype(int); ok = (ij[:, 0] >= 0) & (ij[:, 0] < h8) & (ij[:, 1] >= 0) & (ij[:, 1] < w8); m[ij[ok, 0], ij[ok, 1]] = False
rd = ndi.distance_transform_edt(m).astype(np.float32) * 8; np.save(os.path.join(WORK, "rd8.npy"), rd)
# 視点: 航路上と、手動操船で寄り道しそうな沖合の格子
vp = [tuple(p) for p in R[::9]]
for z in np.arange(Z0 + 200, Z1, 450):
    for x in np.arange(X0 + 200, X1, 450):
        j, i = int((z - Z0) / 8), int((x - X0) / 8)
        if 0 <= j < h8 and 0 <= i < w8 and far[j, i] > 70 and rd[j, i] < 1500: vp.append((x, z))
log("視点", len(vp))
vis = np.zeros((h8, w8), np.uint8); NA = 2400; rr = np.arange(16, 13500, 8.0); az = np.arange(NA) / NA * 2 * np.pi
drop = rr * rr / (2 * 6371000 * 1.16); sa, ca = np.sin(az)[:, None], np.cos(az)[:, None]
for x, z in vp:
    i = ((x + sa * rr - X0) / 8).astype(np.int32); j = ((z + ca * rr - Z0) / 8).astype(np.int32); k = (i >= 0) & (i < w8) & (j >= 0) & (j < h8)
    i[~k] = 0; j[~k] = 0; h = S8[j, i]; h[~k] = -999
    e = (h - 7 - drop) / rr; cm = np.maximum.accumulate(e, 1); prev = np.concatenate([np.full((NA, 1), -9.0), cm[:, :-1]], 1); v = ((h + 2.5 - 7 - drop) / rr >= prev) & k
    vis[j[v], i[v]] = 1
vis &= L8.astype(np.uint8); log("可視セル", vis.sum(), "陸に占める割合", (vis.sum() / L8.sum()).round(3))
v2 = ndi.binary_dilation(ndi.binary_closing(vis, iterations=2), iterations=2); np.save(os.path.join(WORK, "vis8.npy"), v2); log("膨張後", v2.sum() * 64 / 1e6, "km2")
o = np.zeros((h8, w8, 3), np.uint8); o[L8] = 60; o[v2] = (90, 160, 90); o[vis > 0] = (200, 220, 120)
for a, b in ij[ok]: o[max(0, a - 1):a + 2, max(0, b - 1):b + 2] = (255, 80, 60)
Image.fromarray(o[::2, ::2]).save(os.path.join(WORK, "world_dem.png"))
