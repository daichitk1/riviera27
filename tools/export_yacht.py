"""ノイズを取った焼き込み(denoise.py の出力)を、継ぎ目をそろえて絵にし、頂点表と一緒に書き出す。
出力: web/assets/yacht/{mesh.png, lmA.webp, lmB.webp, lmC.webp, lmH.webp}。明かりの絵は、暗い島と明るい島が隣り合うので、にじみの出ない無劣化で保存する"""
import json, os, sys, time
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
from geo_common import WORK, ASSETS
from pack import pack
from seams import Seams
import lightmask as LM
T0 = time.time(); OUT = os.path.join(ASSETS, "yacht"); os.makedirs(OUT, exist_ok=True); L = lambda k: np.load(os.path.join(WORK, f"den_{k}.npy"))
D = {k: v for k, v in np.load(os.path.join(WORK, "yacht_mesh.npz")).items()}; pos, nrm, va = LM.load(D); H, W = va.shape; ONE = (sys.argv[1:] or [""])[0]; SE = None if ONE == "mesh" else Seams(D, np.abs(pos).sum(-1) > 0, va); FL = LM.filler(pos, nrm, va); fill = lambda a: SE.gutter(FL(a)); meta = {}      # 「col」は色の図だけ、「mesh」は形だけを書き出す
from concurrent.futures import ProcessPoolExecutor
def hue(a, h=.08):
    """回り込む光の色。暗い面ほど誤差が大きいので、展開図の上ではなく船内の空間で、同じ向きの面どうしをならす。
    周りも暗ければ広い範囲の色を、それも暗ければ無彩色を使う。平均が1の倍率を返す"""
    p, n, c = pos[va].astype(np.float32), nrm[va].astype(np.float32), a[va]; lo = p.min(0) - 4 * h; g = (p - lo) / h; sh = tuple(np.ceil(g.max(0)).astype(int) + 5); i = np.ravel_multi_index(tuple(np.round(g).astype(int).T), sh); o = np.zeros_like(c); q = tuple(g.T)
    for ax in range(3):
        for sg in (1, -1):
            w = np.where(n[:, ax] * sg > 0, n[:, ax] ** 2, 0); u = np.nonzero(w > 1e-4)[0]
            if not len(u): continue
            t = np.bincount(i[u], w[u], np.prod(sh)).reshape(sh); near, far = ndi.gaussian_filter(t, 1.25), ndi.gaussian_filter(t, 5)
            for ch in range(3):
                f = np.bincount(i[u], w[u] * c[u, ch], np.prod(sh)).reshape(sh); f = ndi.gaussian_filter(f, 1.25) / np.maximum(near, 1e-6) + .15 * ndi.gaussian_filter(f, 5) / np.maximum(far, 1e-6); o[u, ch] += w[u] * ndi.map_coordinates(f.astype(np.float32), [x[u] for x in q], order=1)
    out = np.ones_like(a); out[va] = (o + .004) / (o.mean(-1, keepdims=True) + .004); return out
def cloth(a, inner=.60):
    """窓の薄い布は光を通すので、ひだの奥も黒く沈まない。同じ高さで部屋に向いた所の明るさを基準に、奥の暗さを和らげる"""
    for r in D["r"]:
        if str(D["mats"][r[1]]) != "sheer": continue
        im = Image.new("1", (W, H)); dr = ImageDraw.Draw(im); [dr.polygon([(x * W - .5, y * H - .5) for x, y in t], fill=1, outline=1) for t in D["u1"][D["f"][r[2]:r[2] + r[3]]]]
        m = np.array(im) & va; y = pos[m][:, 2]; b = np.round((y - y.min()) / .04).astype(int); n = b.max() + 1; q = a[m]; top = np.stack([[np.percentile(q[b == k, c], 85) if (b == k).any() else np.nan for k in range(n)] for c in range(3)], 1); ok = ~np.isnan(top[:, 0]); at = np.arange(n)
        top = np.stack([np.interp((y - y.min()) / .04, at, ndi.gaussian_filter1d(np.interp(at, at[ok], top[ok, c]), 1.5)) for c in range(3)], 1); a[m] = top * inner + np.minimum(q, top * 1.2) * (1 - inner)
    return a
def save(k, a):
    p = os.path.join(OUT, f"lm{k}.webp"); Image.fromarray(a[::-1]).save(p, lossless=True, quality=80, method=5); print(f"{time.time()-T0:.1f}s lm{k} {os.path.getsize(p)/1e6:.2f}MB", flush=True)
def job(k):
    if k == "col":
        save("H", np.clip(np.round(fill(hue(L(k))) * 110), 0, 255).astype(np.uint8)); return k, None
    a = fill(np.sqrt(cloth(L(k)))) ** 2
    sc = np.maximum(np.percentile(a[va], 99.7, axis=0), 1e-3) if k != "a" else np.full(3, .75)
    if k == "b": sc[0] = .75
    save(k.upper(), np.round(np.sqrt(np.clip(a / sc, 0, 1)) * 255).astype(np.uint8)); return k, sc.tolist()
if ONE == "col": job("col"); sys.exit()
if ONE == "mesh": from unpack import unpack; meta["scale"] = unpack(os.path.join(OUT, "mesh.png"))[1]["scale"]
else:
  with ProcessPoolExecutor(4) as ex: meta["scale"] = {k: v for k, v in ex.map(job, ["a", "b", "c", "col"]) if v}
print(f"{time.time()-T0:.1f}s 明るさ", meta)
def unseen(F, g):
    """歩ける場所のどこに立っても、どの席に座っても見えない灯具の面(天井の縁に隠した間接照明の帯など)を探す。明かりの計算には要るが、描く必要はない"""
    import bpy                     # mathutils より先に読む
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rng = np.random.default_rng(0); J = json.load(open(os.path.join(WORK, "layout.json"))); eye = np.array([[x, y + 1.6, z] for x, y, z, _ in json.load(open(os.path.join(WORK, "walk.json")))["walk"]] + [[s["p"][0], s["y"] + s["eye"], s["p"][1]] for s in J["SEATS"] for _ in range(60)]); V = D["v"].astype(float)
    wall = np.concatenate([D["f"][r[2]:r[2] + r[3]] for r in D["r"] if not str(D["groups"][r[0]]).startswith("d_") and str(D["mats"][r[1]]) not in ("glass", "tint", "leaf")]); T = BVHTree.FromPolygons([Vector(p) for p in V], [tuple(map(int, t)) for t in wall]); out = np.zeros(len(F), bool)
    nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); q = np.arange(len(F)); ax = np.abs(nn).argmax(1); c = V[F].mean(1); mid = np.stack([np.bincount(g, c[:, i]) / np.maximum(np.bincount(g), 1) for i in range(3)], 1)[g]; side = g * 12 + ax * 4 + (nn[q, ax] > 0) * 2 + (c[q, ax] > mid[q, ax])      # 灯具ごと、向きごと、内側と外側に分けて調べる
    ext = np.stack([np.array([np.ptp(V[np.unique(F[g == k])][:, i]) for k in range(g.max() + 1)]) for i in range(3)], 1); cove = (ext[:, 0] > 2) & (ext[:, 2] > 2) & (ext[:, 1] < .01)      # 天井の縁を一周する帯。縁から1mmほどのぞくだけの面(視線の0.15%未満)も描かない
    for k in np.unique(side):
        w = side == k; t = V[F[w]]; n = nn[w].copy(); a = np.linalg.norm(n, axis=1); n /= np.maximum(a, 1e-12)[:, None]; hit, need = 0, 36 if cove[k // 12] else 1
        for _ in range(60):
            i = rng.choice(len(t), 400, p=a / a.sum()); b = rng.dirichlet([1, 1, 1], 400); p = np.einsum("ij,ijk->ik", b, t[i]) + n[i] * .0015; e = eye[rng.integers(0, len(eye), 400)] + [0, 1, 0] * rng.uniform(-.12, .12, (400, 1)); d = e - p; l = np.linalg.norm(d, axis=1); d /= l[:, None]
            for j in np.nonzero((d * n[i]).sum(1) > 0)[0]:
                hit += T.ray_cast(Vector(p[j]), Vector(d[j]), float(l[j]))[0] is None
                if hit >= need: break
            if hit >= need: break
        out[w] = hit < need
    return out
def light_lamps():
    """灯具(笠・帯・円板)は光源なので焼き込みに含めていない。近くの面から、ふつうの明るさの1点を選んで参照先にする。
    笠は、向きごとに近くの面の明るさを平均して頂点の色に入れ、窓側が明るく見えるようにする"""
    j, i = np.nonzero(ndi.minimum_filter(va, 9)); p = np.stack([pos[j, i, 0], pos[j, i, 2], -pos[j, i, 1]], 1); nn = np.stack([nrm[j, i, 0], nrm[j, i, 2], -nrm[j, i, 1]], 1); val = np.concatenate([L(k)[j, i] for k in "abc"], 1)
    rs = [r for r in D["r"] if str(D["mats"][r[1]]).startswith("lamp")]; F = np.concatenate([D["f"][r[2]:r[2] + r[3]] for r in rs]); sh = np.concatenate([np.full(r[3], str(D["mats"][r[1]]).endswith("s") and len(str(D["mats"][r[1]])) > 5) for r in rs])
    u = np.unique(F); key = np.unique(np.round(D["v"][u] * 1000).astype(int), axis=0, return_inverse=True)[1].ravel(); re = np.zeros(len(D["v"]), int); re[u] = key; G = re[F]; g = LM.islands(G, key.max() + 1)
    for k in np.unique(g):
        w = np.unique(F[g == k]); V = D["v"][w]; lo, hi = V.min(0), V.max(0); r = .30
        while True:
            q = np.nonzero(((p > lo - r) & (p < hi + r)).all(1))[0]; dd = np.linalg.norm(np.maximum(0, np.maximum(lo - p[q], p[q] - hi)), axis=1); q = q[(dd > .02) & (dd < r)]
            if len(q) > 300 or r > 2: break
            r *= 1.5
        t = np.array([np.percentile(val[q, c], 60 if c < 4 else 35) for c in range(9)]); e = np.abs(np.sqrt(np.maximum(val[q], 0)) - np.sqrt(np.maximum(t, 0))) @ np.array([1, 1, 1, 1, 1, 1, 1, 1, .2]); b = q[e.argmin()]; D["u1"][w] = (i[b] + .5) / W, (j[b] + .5) / H
        if sh[g == k][0]:
            m = q if len(q) < 6000 else np.random.default_rng(0).choice(q, 6000, False); d = V[:, None] - p[m][None]; o = np.exp(-(d ** 2).sum(-1) / .16) * np.maximum(0, D["n"][w] @ nn[m].T) ** 2 + 1e-9; x = (o * val[m, :4].sum(1)).sum(1) / o.sum(1); D["c"][w] = np.round(D["c"][w] * (np.clip(x / x.max(), .2, 1) ** (1 / 2.2))[:, None]).astype(np.uint8)
    no = np.concatenate([np.arange(r[2], r[2] + r[3]) for r in rs])[unseen(F, g)]; SHOW[no] = False; print(f"{time.time()-T0:.1f}s 灯具", len(np.unique(g)), "個の参照先を決めた。どこからも見えない三角形", len(no), "枚は描かない")
SHOW = np.ones(len(D["f"]), bool); light_lamps()
v, n, f = D["v"], D["n"], D["f"]; s = np.abs(n).sum(1, keepdims=True); o = n / s; q = o[:, [0, 2]]; neg = o[:, 1] < 0; q[neg] = ((1 - np.abs(o[:, [2, 0]])) * np.where(o[:, [0, 2]] >= 0, 1, -1))[neg]
# 区画ごとに、材質を1つにまとめて描けるよう 材質番号を頂点に持たせる。頂点は登場順に並べ替える
R = D["r"].copy(); GN = [str(g) for g in D["groups"]] + ["d_saloon_g"]; GL = [i for i, m in enumerate(D["mats"]) if str(m) in ("glass", "tint")]
for r in R:          # ガラスは別に描くので、区画から抜き出す。動く戸のガラスだけは戸と一緒に動かす
    if r[1] in GL and GN[r[0]] != "glass": r[0] = len(GN) - 1 if GN[r[0]] == "d_saloon" else GN.index("glass")
gr = []; order = np.argsort(R[:, 0], kind="stable"); mv = np.zeros(len(v), np.uint8); Fo, off = [], 0
for r in R: mv[np.unique(f[r[2]:r[2] + r[3]])] = r[1]
for g in np.unique(R[:, 0]):
    fs = [f[r[2]:r[2] + r[3]][SHOW[r[2]:r[2] + r[3]]] for r in R[order] if r[0] == g]; F = np.concatenate(fs); u, fi = np.unique(F.ravel(), return_index=True); od = u[np.argsort(fi)]; gr.append([GN[g], off, len(F)]); Fo.append(F); off += len(F)
F = np.concatenate(Fo); u, fi = np.unique(F.ravel(), return_index=True); od = u[np.argsort(fi)]; re = np.full(len(v), -1); re[od] = np.arange(len(od)); F = re[F]; v, q, mv = v[od], q[od], mv[od]; u0, u1, col = D["u0"][od], D["u1"][od], D["c"][od]
pack(os.path.join(OUT, "mesh.png"), {"p": (np.round(v * 2000).astype(np.int16), 1), "n": (np.round(q * 32000).astype(np.int16), 1), "u": (np.round(u0 * 850).clip(-32767, 32767).astype(np.int16), 1), "l": (np.round(u1 * 65535).astype(np.uint16), 1), "c": (np.concatenate([col, mv[:, None]], 1), 0), "i": (F.astype(np.uint32), 1)}, {"groups": gr, "mats": [str(m) for m in D["mats"]], "scale": meta["scale"], "ps": 1 / 2000, "us": 1 / 850})
