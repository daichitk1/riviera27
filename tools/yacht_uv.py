"""焼き込み用の展開図(uv1)を作り、区画・材質ごとに並べた頂点表へまとめる。出力: data/work/yacht_mesh.npz"""
import pickle, os, time
import numpy as np, xatlas
from scipy.spatial import cKDTree
from geo_common import WORK
T0 = time.time(); P = pickle.load(open(os.path.join(WORK, "yacht_parts.pkl"), "rb")); SKIP = lambda m: m in ("glass", "tint", "navR", "navG", "navW") or m.startswith("lamp")
groups = ["hull", "ext", "up", "sal", "low", "glass", "d_saloon", "d_master", "d_wheel", "d_levP", "d_levS", "d_radar"]; mats = sorted({p[1] for p in P}); P.sort(key=lambda p: (groups.index(p[0]), mats.index(p[1])))
def clean(V, F):      # つぶれた三角形(同じ点を2回使う、または面積がほぼ0)を除く。残すと焼き込みの読み込みが落ちる
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; return F[(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 2e-9) & (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
P = [(g, m, V, N, UV, clean(V, F), lm, c) for g, m, V, N, UV, F, lm, c in P]
def stitch(P, tol=2e-4):
    """辺の途中に別の面の頂点が乗っている所(T字のつなぎ目)は、描くときの丸めで細かな穴が光って見える。
    その点で三角形を割り、向かい合う辺どうしの頂点をそろえる。割った点は相手の頂点の位置をそのまま使う"""
    o = np.r_[0, np.cumsum([len(p[2]) for p in P])]; X = np.concatenate([p[2] for p in P]); Q, i1, w = np.unique(np.round(X * 20000).astype(np.int64), axis=0, return_index=True, return_inverse=True); w = w.ravel(); C = X[i1]
    G = np.concatenate([p[5] + a for p, a in zip(P, o)]); own = np.repeat(np.arange(len(P)), [len(p[5]) for p in P]); F = w[G]; nf = len(F)
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); _, i, c = np.unique(E[:, 0] * len(Q) + E[:, 1], return_index=True, return_counts=True); b = i[c == 1]; b = b[E[b, 0] != E[b, 1]]      # 片側にしか面がない辺
    f, k = b % nf, b // nf; A, B = C[F[f, k]], C[F[f, (k + 1) % 3]]; L = np.linalg.norm(B - A, axis=1); near = cKDTree(C).query_ball_point((A + B) / 2, L / 2, workers=4); cut = {}; ne = 0
    for e, q in enumerate(near):
        q = np.array(q); q = q[(q != F[f[e], k[e]]) & (q != F[f[e], (k[e] + 1) % 3])]
        if not len(q): continue
        d = (B[e] - A[e]) / L[e]; r = C[q] - A[e]; t = r @ d; h = np.linalg.norm(r - t[:, None] * d, axis=1); m = (h < tol) & (t > 1e-3) & (t < L[e] - 1e-3)
        if m.any(): j = np.argsort(t[m]); cut.setdefault(f[e], [[], [], []])[k[e]] = [(t[m][x] / L[e], q[m][x]) for x in j]; ne += 1
    new = [([], [], [], []) for _ in P]; drop = [set() for _ in P]; f0 = np.r_[0, np.cumsum([len(p[5]) for p in P])]
    def split(tri, pts, add):          # tri: 頂点3つ, pts: 辺ごとの (割合, 相手の点)。点のある辺から扇形に割る
        e = next((e for e in range(3) if pts[e]), None)
        if e is None: add(tri); return
        a, b, c = tri[e], tri[(e + 1) % 3], tri[(e + 2) % 3]; ch = [a] + [mk(a, b, t, q) for t, q in pts[e]] + [b]; n = len(ch) - 1
        for j in range(n): split((ch[j], ch[j + 1], c), [[], pts[(e + 1) % 3] if j == n - 1 else [], pts[(e + 2) % 3] if j == 0 else []], add)
    for fi, pts in cut.items():
        pk = own[fi]; g, m, V, N, UV, FF, lm, col = P[pk]; nv, nn, nu, ff = new[pk]; drop[pk].add(fi - f0[pk]); n0 = len(V); at = lambda i, base, ext: base[i] if i < n0 else ext[i - n0]
        def mk(a, b, t, q): x = at(a, N, nn) * (1 - t) + at(b, N, nn) * t; nv.append(C[q]); nn.append(x / max(np.linalg.norm(x), 1e-9)); nu.append(at(a, UV, nu) * (1 - t) + at(b, UV, nu) * t); return n0 + len(nv) - 1
        split(tuple(FF[fi - f0[pk]]), pts, ff.append)
    out = []
    for pk, (g, m, V, N, UV, FF, lm, col) in enumerate(P):
        nv, nn, nu, ff = new[pk]
        if ff: keep = np.ones(len(FF), bool); keep[list(drop[pk])] = False; V = np.concatenate([V, nv]); N = np.concatenate([N, nn]); UV = np.concatenate([UV, nu]); FF = clean(V, np.concatenate([FF[keep], np.array(ff, int)]))
        out.append((g, m, V, N, UV, FF, lm, col))
    print(f"{time.time()-T0:.1f}s つなぎ目をそろえた: 辺", ne, "三角形", nf, "->", sum(len(p[5]) for p in out)); return out
for _ in range(5):
    n = sum(len(p[5]) for p in P); P = stitch(P)
    if sum(len(p[5]) for p in P) == n: break
A = xatlas.Atlas(); idx = []
for k, (g, m, V, N, UV, F, lm, c) in enumerate(P):
    if SKIP(m): continue
    s = np.sqrt(max(lm, .03)); A.add_mesh((V * s).astype(np.float32), F.astype(np.uint32), N.astype(np.float32)); idx.append(k)
co = xatlas.ChartOptions(); co.max_iterations = 1; co.max_cost = 3.0; co.normal_seam_weight = 2.0; po = xatlas.PackOptions(); po.resolution = 2048; po.padding = 2; po.bilinear = True; po.create_image = False; po.bruteForce = False
A.generate(co, po); print(f"{time.time()-T0:.1f}s 展開", A.width, A.height, "枚", A.atlas_count, "島", A.chart_count, "利用率", round(A.utilization, 3) if np.isscalar(A.utilization) else A.utilization, "密度", A.texels_per_unit)
VV, NN, U0, U1, CC, FF, rng_ = [], [], [], [], [], [], []; n0 = f0 = 0; at = {k: i for i, k in enumerate(idx)}; Wd, Hd = A.width, A.height
for k, (g, m, V, N, UV, F, lm, c) in enumerate(P):
    if k in at: vm, ix, uv = A[at[k]]; V, N, UV, F = V[vm], N[vm], UV[vm], ix.astype(int); uv = np.asarray(uv); uv = uv / np.array([Wd, Hd]) if uv.max() > 1.5 else uv
    else: uv = np.zeros((len(V), 2))
    VV.append(V); NN.append(N); U0.append(UV); U1.append(uv); CC.append(np.tile(np.array(c, np.uint8), (len(V), 1))); FF.append(F + n0); rng_.append((groups.index(g), mats.index(m), f0, len(F))); n0 += len(V); f0 += len(F)
np.savez(os.path.join(WORK, "yacht_mesh.npz"), v=np.concatenate(VV), n=np.concatenate(NN), u0=np.concatenate(U0), u1=np.concatenate(U1), c=np.concatenate(CC), f=np.concatenate(FF), r=np.array(rng_), groups=np.array(groups), mats=np.array(mats)); print("頂点", n0, "三角形", f0, f"{time.time()-T0:.1f}s")
