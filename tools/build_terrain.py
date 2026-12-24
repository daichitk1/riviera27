"""沿岸の地形メッシュ。見える所・航路に近い所ほど細かい三角形にし、海岸線は OSM の線にそろえて垂直の壁を下ろす。
出力: web/assets/world/terrain.png(配列), terrain のタイル情報"""
import json, pickle, time
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
from shapely import contains_xy, prepare
from shapely.geometry import box, LineString, MultiLineString
from geo_common import *
from pack import pack
T0 = time.time(); log = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
D = np.load(os.path.join(WORK, "dtm2.npy")); L = np.load(os.path.join(WORK, "land2.npy")); vis = np.load(os.path.join(WORK, "vis8.npy")); rd = np.load(os.path.join(WORK, "rd8.npy")); land = pickle.load(open(os.path.join(WORK, "land.pkl"), "rb"))["land"]
H, W2 = D.shape; TS = 1024.0; N = 512; NX = W2 // N; NZ = H // N          # 端の半端は使わない(南と東は海)
NX += 1; NZ += 1
Dp = np.pad(D, ((0, NZ * N + 1 - H), (0, NX * N + 1 - W2)), mode="edge"); Lp = np.pad(L, ((0, NZ * N + 1 - H), (0, NX * N + 1 - W2)))
G = ndi.gaussian_filter(Dp, 0.8); near = lambda A, j, i: A[np.minimum(j // 4, A.shape[0] - 1), np.minimum(i // 4, A.shape[1] - 1)]
# 四分木: 粗い格子から、双線形補間との誤差が許容を超えるセルだけ割る
nodes = np.zeros(Dp.shape, bool); act = None
for n in (64, 32, 16, 8, 4, 2):
    rows, cols = NZ * N // n, NX * N // n; js, is_ = np.arange(rows) * n, np.arange(cols) * n; J, I = np.meshgrid(js, is_, indexing="ij")
    if act is None: act = np.ones((rows, cols), bool)
    else: act = np.repeat(np.repeat(split, 2, 0), 2, 1)
    Lb = np.lib.stride_tricks.sliding_window_view(Lp, (n + 1, n + 1))[::n, ::n].any((2, 3)); act &= Lb
    for a, b in ((0, 0), (0, n), (n, 0), (n, n)): nodes[J[act] + a, I[act] + b] = True
    if n == 2: log(n * 2, "m", act.sum()); break
    c = [G[J + a, I + b] for a, b in ((0, 0), (0, n), (n, 0), (n, n))]; err = np.zeros((rows, cols), np.float32); st = max(1, n // 8)
    for a in range(0, n + 1, st):
        for b in range(0, n + 1, st): fa, fb = a / n, b / n; err = np.maximum(err, np.abs(G[J + a, I + b] - ((c[0] * (1 - fb) + c[1] * fb) * (1 - fa) + (c[2] * (1 - fb) + c[3] * fb) * fa)))
    r = near(rd, J + n // 2, I + n // 2); v = np.zeros_like(act); 
    for a in (0, n // 2, n): 
        for b in (0, n // 2, n): v |= near(vis, J + a, I + b)
    tol = np.clip(r * 0.0013, 0.45, 7) * np.where(v, 1, 5); split = act & (err > tol) & ((r < 5200) | (n > 4)); 
    if n == 4: split &= (r < 1300) & v
    if n == 8: split &= (r < 3200) | (err > 6)
    log(n * 2, "m", act.sum(), "分割", split.sum())
nodes &= Lp; jj, ii = np.nonzero(nodes); PX, PZ, PY = X0 + ii * 2.0, Z0 + jj * 2.0, G[jj, ii]; prepare(land)
inner = contains_xy(land, PX, PZ); jj, ii, PX, PZ, PY = [a[inner] for a in (jj, ii, PX, PZ, PY)]; log("内部の点", len(PX))
# 海岸線の点。タイル境界との交点を必ず含める
Ei = ndi.distance_transform_edt(~L, return_distances=False, return_indices=True)
def coast_h(x, z, nx, nz):
    best = np.zeros(len(x)); 
    for k in (1.5, 3.0, 4.5): j = np.clip(((z + nz * k - Z0) / 2).astype(int), 0, H - 1); i = np.clip(((x + nx * k - X0) / 2).astype(int), 0, W2 - 1); best = np.maximum(best, D[Ei[0][j, i], Ei[1][j, i]] * (1 if k < 2 else 0.8))
    return np.clip(best, 0.25, 60)
CX, CZ, CY = [], [], []; xs = X0 + np.arange(NX + 1) * TS; zs = Z0 + np.arange(NZ + 1) * TS; tot = 0
for g in getattr(land, "geoms", [land]):
    for ring in [g.exterior, *g.interiors]:
        P = np.array(ring.coords); s = 0; out = []
        for a, b in zip(P[:-1], P[1:]):
            m = (a + b) / 2; j, i = int((m[1] - Z0) / 8), int((m[0] - X0) / 8); 
            if not (0 <= j < rd.shape[0] and 0 <= i < rd.shape[1]): continue
            d = rd[j, i]; step = 3.5 if d < 900 else 7 if d < 2500 else 14
            ln = np.hypot(*(b - a)); k = max(1, int(np.ceil(ln / step))); ts = set(np.arange(k) / k)
            for q, ax in ((xs, 0), (zs, 1)):
                if b[ax] != a[ax]: t = (q - a[ax]) / (b[ax] - a[ax]); ts |= set(t[(t > 1e-6) & (t < 1)])
            ts = np.array(sorted(ts)); p = a + (b - a) * ts[:, None]; n = np.array([-(b - a)[1], (b - a)[0]]) / max(ln, 1e-6); t0 = m + n * 1.0
            if not contains_xy(land, t0[0], t0[1]): n = -n
            CX.append(p[:, 0]); CZ.append(p[:, 1]); CY.append(coast_h(p[:, 0], p[:, 1], n[0], n[1]))
CX, CZ, CY = map(np.concatenate, (CX, CZ, CY)); log("海岸線の点", len(CX))
# 海岸線に近すぎる内部の点は除く
from scipy.spatial import cKDTree
kd = cKDTree(np.c_[CX, CZ]); dd, _ = kd.query(np.c_[PX, PZ], distance_upper_bound=3.0); k = ~np.isfinite(dd); PX, PZ, PY = PX[k], PZ[k], PY[k]
AX, AZ, AY = np.r_[PX, CX], np.r_[PZ, CZ], np.r_[PY, CY]; isC = np.r_[np.zeros(len(PX), bool), np.ones(len(CX), bool)]
gz, gx = np.gradient(ndi.gaussian_filter(Dp, 1.6), 2.0)
def normal(x, z): j = np.clip(((z - Z0) / 2).round().astype(int), 0, Dp.shape[0] - 1); i = np.clip(((x - X0) / 2).round().astype(int), 0, Dp.shape[1] - 1); n = np.stack([-gx[j, i], np.ones(len(x)), -gz[j, i]], 1); return n / np.linalg.norm(n, axis=1, keepdims=True)
tiles, V, NN, IX = [], [], [], []; nv = 0
for tz in range(NZ):
    for tx in range(NX):
        x0, z0 = X0 + tx * TS, Z0 + tz * TS; e = 0.01; k = (AX >= x0 - e) & (AX <= x0 + TS + e) & (AZ >= z0 - e) & (AZ <= z0 + TS + e)
        if k.sum() < 4: continue
        a, b = tz * 128, tx * 128; vb = vis[a:a + 128, b:b + 128]
        if not vb.any(): continue
        x, z, y, c = AX[k], AZ[k], AY[k], isC[k]; q = np.unique(np.round(np.c_[x - x0, z - z0] * 32).astype(int), axis=0, return_index=True)[1]; x, z, y, c = x[q], z[q], y[q], c[q]
        if len(x) < 4: continue
        try: T = Delaunay(np.c_[x - x0, z - z0]).simplices
        except Exception as ex: log("skip", tx, tz, ex); continue
        cx, cz = x[T].mean(1), z[T].mean(1); p, q_, r_ = T.T; ar = (x[q_] - x[p]) * (z[r_] - z[p]) - (x[r_] - x[p]) * (z[q_] - z[p]); T = T[contains_xy(land, cx, cz) & (np.abs(ar) > 0.02)]
        if not len(T): continue
        p, q_, r_ = T.T; ar = (x[q_] - x[p]) * (z[r_] - z[p]) - (x[r_] - x[p]) * (z[q_] - z[p]); T[ar > 0] = T[ar > 0][:, [0, 2, 1]]       # 上から見て反時計回り(y上向き)
        n = normal(x, z)
        # 岸壁: 片側にしか三角形がない辺(タイルの縁は除く)を海面下まで伸ばす
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); key = np.sort(E, 1); _, inv, cnt = np.unique(key[:, 0] * 1000003 + key[:, 1], return_inverse=True, return_counts=True); B = E[cnt[inv] == 1]
        lx, lz = x - x0, z - z0; onb = lambda i, j: ((np.abs(lx[i]) < .02) & (np.abs(lx[j]) < .02)) | ((np.abs(lx[i] - TS) < .02) & (np.abs(lx[j] - TS) < .02)) | ((np.abs(lz[i]) < .02) & (np.abs(lz[j]) < .02)) | ((np.abs(lz[i] - TS) < .02) & (np.abs(lz[j] - TS) < .02)); B = B[~onb(B[:, 0], B[:, 1])]
        m = len(x); s0, s1 = B[:, 0], B[:, 1]; en = np.stack([z[s1] - z[s0], np.zeros(len(B)), -(x[s1] - x[s0])], 1); en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-6)
        sx = np.r_[x[s0], x[s1], x[s0], x[s1]]; sz = np.r_[z[s0], z[s1], z[s0], z[s1]]; sy = np.r_[y[s0], y[s1], np.full(2 * len(B), -5.0)]; k = len(B); i0 = m + np.arange(k)
        mx, mz = (x[s0] + x[s1]) / 2, (z[s0] + z[s1]) / 2; fl = contains_xy(land, mx + en[:, 0] * .8, mz + en[:, 2] * .8); en[fl] *= -1
        q1 = np.stack([i0, i0 + 2 * k, i0 + k], 1); q2 = np.stack([i0 + k, i0 + 2 * k, i0 + 3 * k], 1); T = np.r_[T, q1, q2]; x, z, y, n = np.r_[x, sx], np.r_[z, sz], np.r_[y, sy], np.r_[n, np.tile(en, (4, 1))]
        # 頂点を三角形の登場順に並べ替えて圧縮を効かせる
        cen = (np.floor((x[T].mean(1) - x0) / 32) + 1000 * np.floor((z[T].mean(1) - z0) / 32)); T = T[np.argsort(cen, kind="stable")]; fl = T.ravel(); u, first = np.unique(fl, return_index=True); od = u[np.argsort(first)]; re = np.full(len(x), -1); re[od] = np.arange(len(od)); T = re[T]; x, z, y, n = x[od], z[od], y[od], n[od]
        tiles.append([tx, tz, len(x), len(T), round(float(y.min()), 1), round(float(y.max()), 1), round(float(rd[a:a + 128, b:b + 128][vb].min()), 0)]); V.append(np.stack([np.round((x - x0) * 60), np.round((y + 10) * 40), np.round((z - z0) * 60)], 1).astype(np.uint16)); NN.append(np.round(n[:, [0, 2]] * 127).astype(np.int8)); assert len(x) < 65536, len(x); IX.append(T.astype(np.uint16))
log("タイル", len(tiles), "頂点", sum(len(v) for v in V), "三角形", sum(len(v) for v in IX))
pack(os.path.join(ASSETS, "world", "terrain.png"), {"v": (np.concatenate(V), 1), "n": (np.concatenate(NN), 1), "i": (np.concatenate(IX), 1)}, {"x0": X0, "z0": Z0, "ts": TS, "sx": 1 / 60, "sy": 1 / 40, "oy": -10, "tiles": tiles})
json.dump(tiles, open(os.path.join(WORK, "tiles.json"), "w"))
