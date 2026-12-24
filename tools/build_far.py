"""遠景(イタリア国境〜アンティーブ、後背の山)と桟橋。遠景の地形は AWS Terrain Tiles、色は IGN 航空写真の縮小版"""
import json, time, pickle, io, math, urllib.request
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
from shapely.geometry import Polygon
from PIL import Image
from geo_common import *
from pack import pack
T0 = time.time(); log = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
F = np.load(os.path.join(RAW, "far.npz")); A = F["a"].astype(np.float32); Z, tx0, ty0 = int(F["z"]), int(F["x0"]), int(F["y0"]); H, W2 = A.shape; log("far", A.shape, Z, tx0, ty0)
n2 = 2 ** Z * 256
def px2ll(px, py): lon = px / n2 * 360 - 180; lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * py / n2)))); return lon, lat
# 色: zoom 10 の写真タイル
cp = os.path.join(RAW, "far_rgb.npy")
if not os.path.exists(cp):
    zc = 10; f = 2 ** (Z - zc); cx0, cy0, cx1, cy1 = tx0 // f, ty0 // f, (tx0 + W2 // 256 - 1) // f, (ty0 + H // 256 - 1) // f; C = np.full(((cy1 - cy0 + 1) * 256, (cx1 - cx0 + 1) * 256, 3), 255, np.uint8)
    def get(t):
        x, y = t; u = f"https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=ORTHOIMAGERY.ORTHOPHOTOS&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/jpeg&TILEMATRIX={zc}&TILEROW={y}&TILECOL={x}"
        for _ in range(3):
            try: return t, np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30).read())).convert("RGB"))
            except Exception as e: err = e
        return t, None
    with ThreadPoolExecutor(8) as ex:
        for (x, y), im in ex.map(get, [(x, y) for y in range(cy0, cy1 + 1) for x in range(cx0, cx1 + 1)]):
            if im is not None: C[(y - cy0) * 256:(y - cy0 + 1) * 256, (x - cx0) * 256:(x - cx0 + 1) * 256] = im
    oy, ox = (ty0 - cy0 * f) * 256 // f, (tx0 - cx0 * f) * 256 // f; C = C[oy:oy + H // f, ox:ox + W2 // f]; np.save(cp, C)
C = np.load(cp); Image.fromarray(C[::2, ::2]).save(os.path.join(WORK, "far_rgb.png")); log("色", C.shape)
lon, _ = px2ll(tx0 * 256 + np.arange(W2) + .5, 0); _, lat = px2ll(0, ty0 * 256 + np.arange(H) + .5); X, _ = ll2xz(lon, LAT0); _, Zz = ll2xz(LON0, lat); X = np.asarray(X); Zz = np.asarray(Zz)
A = np.where(A < 0.5, 0, A); land = ndi.binary_opening(A > 1.0, iterations=1) | (A > 12)
# 見える所だけ: 航路から放射状に調べる
lay = json.load(open(os.path.join(WORK, "layout.json"))); R = np.array([[p[0], p[1]] for p in lay["route"]]); vis = np.zeros((H, W2), bool); NA = 3000; rr = np.arange(1500, 62000, 45.0); az = np.arange(NA) / NA * 2 * np.pi; drop = rr * rr / (2 * 6371000 * 1.16)
gx = lambda x: np.interp(x, X, np.arange(W2)); gz = lambda z: np.interp(z, Zz, np.arange(H))
for x, z in R[::28]:
    px = x + np.sin(az)[:, None] * rr; pz = z + np.cos(az)[:, None] * rr; i = gx(px).astype(int); j = gz(pz).astype(int); k = (px > X[0]) & (px < X[-1]) & (pz > Zz[0]) & (pz < Zz[-1]); h = np.where(k, A[j, i], -999); e = (h - 8 - drop) / rr; cm = np.maximum.accumulate(e, 1); pv = np.concatenate([np.full((NA, 1), -9.), cm[:, :-1]], 1); v = ((h + 25 - 8 - drop) / rr >= pv) & k & (h > 0.5); vis[j[v], i[v]] = True
vis = ndi.binary_dilation(ndi.binary_closing(vis, iterations=3), iterations=4); log("可視", vis.mean().round(3))
XX, ZZ = np.meshgrid(X, Zz); inb = (XX > X0 + 60) & (XX < X0 + 14 * 1024 - 60) & (ZZ > Z0 + 60) & (ZZ < Z1); near = json.load(open(os.path.join(WORK, "tiles.json"))); nm = np.zeros_like(vis)
for t in near: x0, z0 = X0 + t[0] * 1024, Z0 + t[1] * 1024; nm |= (XX > x0 - 10) & (XX < min(x0 + 1034, X1 - 30)) & (ZZ > z0 - 10) & (ZZ < min(z0 + 1034, Z1 - 30))
rd = np.min([np.hypot(XX - x, ZZ - z) for x, z in R[::60]], 0); use = vis & ~ndi.binary_erosion(nm, iterations=2) & (rd < 60000)
G = ndi.gaussian_filter(A, 0.6); nodes = np.zeros((H, W2), bool); act = None; hh, ww = (H - 1) // 64, (W2 - 1) // 64
for n in (64, 32, 16, 8, 4, 2, 1):
    J, I = np.meshgrid(np.arange(hh * 64 // n) * n, np.arange(ww * 64 // n) * n, indexing="ij"); act = np.ones(J.shape, bool) if act is None else np.repeat(np.repeat(split, 2, 0), 2, 1); U = np.lib.stride_tricks.sliding_window_view(use, (n + 1, n + 1))[::n, ::n][:J.shape[0], :J.shape[1]].any((2, 3)); act &= U
    for a, b in ((0, 0), (0, n), (n, 0), (n, n)): nodes[J[act] + a, I[act] + b] = True
    if n == 1: break
    c = [G[J + a, I + b] for a, b in ((0, 0), (0, n), (n, 0), (n, n))]; err = np.zeros(J.shape, np.float32); st = max(1, n // 8)
    for a in range(0, n + 1, st):
        for b in range(0, n + 1, st): fa, fb = a / n, b / n; err = np.maximum(err, np.abs(G[J + a, I + b] - ((c[0] * (1 - fb) + c[1] * fb) * (1 - fa) + (c[2] * (1 - fb) + c[3] * fb) * fa)))
    r = rd[J + n // 2, I + n // 2]; lm = np.lib.stride_tricks.sliding_window_view(land, (n + 1, n + 1))[::n, ::n][:J.shape[0], :J.shape[1]]; mix = lm.any((2, 3)) & ~lm.all((2, 3)); split = act & ((err > np.clip(r * 0.0016, 6, 90)) | (mix & (r < 26000) & (n * 55 > r * 0.006)))
jj, ii = np.nonzero(nodes); x, z, y = X[ii], Zz[jj], G[jj, ii]; T = Delaunay(np.c_[x, z]).simplices; cj, ci = jj[T].mean(1).astype(int), ii[T].mean(1).astype(int); ok = use[cj, ci] & (land[jj[T], ii[T]].any(1)) & (y[T].max(1) > 1.5)
sz = np.maximum(np.ptp(x[T], 1), np.ptp(z[T], 1)); ok &= sz < 64 * 55 * 1.6; T = T[ok]; y = np.where(land[jj, ii], np.maximum(y, 1.5), -14); a, b, c_ = T.T; ar = (x[b] - x[a]) * (z[c_] - z[a]) - (x[c_] - x[a]) * (z[b] - z[a]); T[ar > 0] = T[ar > 0][:, [0, 2, 1]]
g1, g0 = np.gradient(ndi.gaussian_filter(A, 1.0)); dz = np.gradient(Zz)[:, None]; dx = np.gradient(X)[None]; nx, nz = -(g0 / dx), -(g1 / dz); ln = np.sqrt(nx ** 2 + nz ** 2 + 1); nx, nz = nx / ln, nz / ln
f = H / C.shape[0]; cj, ci = np.clip((jj / f).astype(int), 0, C.shape[0] - 1), np.clip((ii / f).astype(int), 0, C.shape[1] - 1); wm = ndi.binary_dilation((C.min(2) > 225) | (C.sum(2) < 25), iterations=2); wt = ndi.uniform_filter((~wm).astype(np.float32), 5); Cb = ndi.uniform_filter(C.astype(np.float32) * (~wm)[..., None], (5, 5, 1)) / np.maximum(wt, 1e-3)[..., None]; col = Cb[cj, ci]; bad = wt[cj, ci] < .15
rng = np.random.default_rng(5); t = np.clip(y / 1500, 0, 1)[:, None]; sl = np.clip(np.hypot(nx, nz)[jj, ii] * 1.6 - .5, 0, 1)[:, None]; syn = np.array([84, 92, 62.]) * (1 - t) + np.array([128, 124, 108.]) * t; syn = syn * (1 - sl) + np.array([146, 138, 124.]) * sl; syn *= rng.uniform(.88, 1.1, (len(y), 1)); col = np.where(bad[:, None], syn, col)
u, first = np.unique(T.ravel(), return_index=True); od = u[np.argsort(first)]; re = np.full(len(x), -1); re[od] = np.arange(len(od)); T = re[T]; log("遠景 頂点", len(od), "三角形", len(T))
pack(os.path.join(ASSETS, "world", "far.png"), {"x": (np.round(x[od] / 2 + 40000).astype(np.uint32), 1), "z": (np.round(z[od] / 2 + 40000).astype(np.uint32), 1), "y": (np.round((y[od] + 20) * 10).astype(np.uint16), 1), "n": (np.round(np.stack([nx[jj, ii], nz[jj, ii]], 1)[od] * 127).astype(np.int8), 1), "c": (np.clip(col[od], 0, 255).astype(np.uint8), 1), "i": (T.astype(np.uint32), 1)}, {"s": 2, "o": 40000, "sy": .1, "oy": -20})
# ---- 桟橋・防波堤 ----
piers = pickle.load(open(os.path.join(WORK, "land.pkl"), "rb"))["piers"]; S = np.load(os.path.join(WORK, "dsm2.npy"), mmap_mode="r"); raw = np.load(os.path.join(RAW, "mns2.npy"), mmap_mode="r"); N, PT, HT = [], [], []
for g in piers.geoms:
    c = np.array(g.simplify(.15).exterior.coords)[:-1]; m = g.buffer(-.8); m = m if not m.is_empty else g; x0, z0, x1, z1 = m.bounds; q = np.random.default_rng(1).uniform((x0, z0), (x1, z1), (400, 2)); from shapely import contains_xy as cx; q = q[cx(m, q[:, 0], q[:, 1])]; v = raw[np.clip(((q[:, 1] - Z0) / 2).astype(int), 0, raw.shape[0] - 1), np.clip(((q[:, 0] - X0) / 2).astype(int), 0, raw.shape[1] - 1)] if len(q) else np.array([1.]); v = v[np.isfinite(v)]; h = float(np.clip(np.percentile(v, 35), .55, 3.2)) if len(v) else .8
    if g.area > 3000: h = max(h, 1.6)
    if g.exterior.is_ccw: c = c[::-1]
    N.append(len(c)); PT += c.tolist(); HT.append(h)
json.dump({"n": N, "p": [round(v, 2) for q in PT for v in q], "h": [round(h, 2) for h in HT]}, open(os.path.join(ASSETS, "world", "piers.json"), "w"), separators=(",", ":")); log("桟橋", len(N), "高さ", np.percentile(HT, [0, 25, 50, 75, 100]).round(2))
