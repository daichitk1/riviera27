"""艇のモデルを組む道具。船体座標(x=右舷, y=上, z=船尾)のまま numpy で面を作り、材質と区画ごとに集める。"""
import math
import numpy as np
from shapely.geometry import Polygon, box as sbox, LineString
from shapely.ops import unary_union
import mapbox_earcut as earcut

PARTS = []          # (区画, 材質, V, N, UV, F, 焼き込み密度, 色)
CUR = {"col": (255, 255, 255)}


def hexc(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class tint:
    """with tint('c8a23a'): の間に作る部品へ色を付ける"""
    def __init__(s, c): s.c = hexc(c)
    def __enter__(s): s.o = CUR["col"]; CUR["col"] = s.c
    def __exit__(s, *a): CUR["col"] = s.o


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


def corner_normals(V, F, ang):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(fn, axis=1); fu = fn / np.maximum(ar, 1e-12)[:, None]
    _, w = np.unique(np.round(V * 5000).astype(np.int64), axis=0, return_inverse=True); w = w.ravel()
    c = w[F].ravel(); fi = np.repeat(np.arange(len(F)), 3); od = np.argsort(c, kind="stable"); cs = c[od]; st = np.flatnonzero(np.r_[True, cs[1:] != cs[:-1]]); cnt = np.diff(np.r_[st, len(cs)])
    rep = np.repeat(cnt, cnt); a = np.repeat(np.arange(len(cs)), rep); s0 = np.repeat(np.repeat(st, cnt), rep); k = np.arange(len(a)) - np.repeat(np.r_[0, np.cumsum(rep)[:-1]], rep); b = s0 + k
    fa, fb = fi[od[a]], fi[od[b]]; ok = (fu[fa] * fu[fb]).sum(1) > math.cos(math.radians(ang)); N = np.zeros((len(F) * 3, 3)); 
    e1 = V[F] - np.roll(V[F], 1, 1); e2 = np.roll(V[F], -1, 1) - V[F]; an = np.arccos(np.clip(-(e1 * e2).sum(2) / np.maximum(np.linalg.norm(e1, axis=2) * np.linalg.norm(e2, axis=2), 1e-12), -1, 1)).ravel()
    np.add.at(N, od[a[ok]], fu[fb[ok]] * an[od[b[ok]]][:, None]); ln = np.linalg.norm(N, axis=1); bad = ln < 1e-9; N[bad] = np.repeat(fu, 3, 0)[bad]; return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def put(g, m, V, F, N=None, UV=None, grain="z", lm=1.0, smooth=42, uvo=(0, 0), T=None, at=None, us=1.0):
    """g=区画, m=材質。UV は指定がなければ m 単位の箱投影(u が木目・板の方向)"""
    V = np.asarray(V, float); F = np.asarray(F, int)
    if len(F) == 0: return
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); F = F[a > 1e-10]
    cn = corner_normals(V, F, smooth) if N is None else np.asarray(N, float)[F].reshape(-1, 3); P = V[F].reshape(-1, 3)
    if N is not None:         # 与えた法線に面の向きを合わせる
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fl = (fn * cn.reshape(-1, 3, 3).mean(1)).sum(1) < 0
        if fl.any(): F = F.copy(); F[fl] = F[fl][:, [0, 2, 1]]; cn = np.asarray(N, float)[F].reshape(-1, 3); P = V[F].reshape(-1, 3)
    if UV is None:
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ax = np.repeat(np.abs(fn).argmax(1), 3); gi = "xyz".index(grain); uv = np.zeros((len(P), 2))
        for k in range(3):
            o = [q for q in range(3) if q != k]; u = gi if gi != k else o[1] if k != 1 else 2; v = [q for q in o if q != u][0]; s = ax == k; uv[s] = P[s][:, [u, v]] * us + uvo
    else: uv = np.asarray(UV, float)[F].reshape(-1, 2)
    if T is not None: P = P @ np.asarray(T).T; cn = cn @ np.asarray(T).T
    if at is not None: P = P + np.asarray(at, float)
    key = np.concatenate([np.round(P * 10000), np.round(cn * 500), np.round(uv * 4000)], 1).astype(np.int64); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    PARTS.append((g, m, P[idx], cn[idx], uv[idx], inv.reshape(-1, 3), lm, CUR["col"]))


def grid(nu, nv, wrap=False):
    f = []; q = nu if wrap else nu - 1
    for i in range(q):
        for j in range(nv - 1): a, b = i * nv + j, ((i + 1) % nu) * nv + j; f += [(a, b, b + 1), (a, b + 1, a + 1)]
    return np.array(f)


def rbox(x0, x1, y0, y1, z0, z1, r=0.012, seg=2, sub=(1, 1, 1), crown=None, taper=None):
    """角を丸めた箱。crown=(x,y,z) は各面のふくらみ(クッション用)、sub は面の分割数"""
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); h = np.array([abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]) / 2; r = min(r, h.min() * 0.98); ofs = r * np.tan(np.pi / 4 * np.arange(seg + 1) / seg); ln = []
    for a in range(3):
        i = h[a] - r; mid = np.linspace(-i, i, sub[a] + 1); ln.append(np.r_[-(i + ofs[::-1]), mid[1:-1], i + ofs])
    Vs, Fs, Ns, n0 = [], [], [], 0
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3; A, B = np.meshgrid(ln[b], ln[d], indexing="ij")
        for s in (-1, 1):
            q = np.zeros((A.size, 3)); q[:, a] = s * h[a]; q[:, b] = A.ravel(); q[:, d] = B.ravel(); inn = np.clip(q, -(h - r), h - r); dr = q - inn; nn = dr / np.maximum(np.linalg.norm(dr, axis=1, keepdims=True), 1e-9); v = inn + nn * r
            f = grid(len(ln[b]), len(ln[d])); f = f if s > 0 else f[:, [0, 2, 1]]; Vs.append(v); Ns.append(nn); Fs.append(f + n0); n0 += len(v)
    V, F, N = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)
    if crown is not None:
        u = V / h; k = 1 - np.clip(np.abs(u), 0, 1) ** 3.2
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3
            if crown[a]: V[:, a] += np.sign(u[:, a]) * np.clip((np.abs(u[:, a]) - .5) * 2, 0, 1) * crown[a] * k[:, b] * k[:, d]
        N = None
    if taper is not None: ax, amt, by = taper; k = 1 + amt * (V[:, by] / h[by]); V[:, ax] *= k; N = None
    return V + c, F, N


def cushion(x0, x1, y0, y1, z0, z1, r=0.045, crown=(0.006, 0.018, 0.006)):
    n = lambda a, b: max(3, int(abs(b - a) / 0.09)); return rbox(x0, x1, y0, y1, z0, z1, r, 3, (n(x0, x1), 3, n(z0, z1)), crown)


def frames(P, up=(0, 1, 0), closed=False):
    P = np.asarray(P, float); T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); A = np.zeros_like(P); u = np.asarray(up, float); u = u if abs(T[0] @ u) < .95 else np.array([1., 0, 0]); a = np.cross(T[0], u); a /= np.linalg.norm(a)
    for i in range(len(P)): a = a - T[i] * (a @ T[i]); a /= max(np.linalg.norm(a), 1e-9); A[i] = a
    return T, A, np.cross(A, T)


def sweep(P, prof, up=(0, 1, 0), closed=False, caps=True, scale=None, fixed=False):
    """prof: (n,2) の閉じた断面。第1成分は進行方向の右、第2成分は上"""
    P = np.asarray(P, float); T, A, B = frames(P, up, closed); prof = np.asarray(prof, float)
    if fixed: A = np.cross(T, np.asarray(up, float)); A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9); B = np.cross(A, T)
    n, k = len(P), len(prof); s = np.ones((n, 2)) if scale is None else np.asarray(scale, float).reshape(n, -1) * np.ones((n, 2)); V = (P[:, None] + A[:, None] * (prof[None, :, :1] * s[:, None, :1]) + B[:, None] * (prof[None, :, 1:] * s[:, None, 1:])).reshape(-1, 3); f = []
    for i in range(n if closed else n - 1):
        for j in range(k): a, b, c, d = i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k; f += [(a, b, c), (a, c, d)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; UV = np.stack([np.repeat(L, k), np.tile(q, n)], 1); F = np.array(f)
    if caps and not closed:
        t = earcut.triangulate_float64(prof, np.array([k], np.uint32)).reshape(-1, 3).astype(int); q = np.roll(prof, -1, 0); t = t if (prof[:, 0] * q[:, 1] - q[:, 0] * prof[:, 1]).sum() > 0 else t[:, ::-1]      # earcut はいつも左回りで返すので、断面の回り順にそろえる
        m = len(V); V = np.concatenate([V, V[:k], V[(n - 1) * k:]]); UV = np.concatenate([UV, prof * s[0], prof * s[-1]]); F = np.concatenate([F, t + m, t[:, ::-1] + m + k])      # 端の面は側面と頂点を分け、断面の座標で模様を貼る
    vol = np.einsum("ij,ij->i", V[F[:, 0]] - V.mean(0), np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])).sum()
    if vol < 0: F = F[:, [0, 2, 1]]
    return V, F, UV


def circle(r, n=10, rx=None): a = np.arange(n) / n * 2 * np.pi; return np.stack([np.cos(a) * (rx or r), np.sin(a) * r], 1)


def tube(g, m, P, r=0.019, n=8, closed=False, lm=.35, sm=0):
    P = np.asarray(P, float)
    if sm: P = smooth_path(P, sm, closed)
    V, F, UV = sweep(P, circle(r, n), closed=closed); put(g, m, V, F, UV=UV, lm=lm, smooth=50)


def smooth_path(P, step=0.12, closed=False):
    """折れ線を角丸の曲線に(Catmull-Rom)"""
    P = np.asarray(P, float); n = len(P); out = []; q = n if closed else n - 1; at = lambda i: P[i % n] if closed else P[max(0, min(n - 1, i))]
    for i in range(q):
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2); k = max(2, int(np.linalg.norm(p2 - p1) / step)); t = (np.arange(k) / k)[:, None]
        d1, d2, d3 = [max(1e-6, np.linalg.norm(b - a)) ** .5 for a, b in ((p0, p1), (p1, p2), (p2, p3))]; m1 = (p2 - p1) if (i == 0 and not closed) else d2 * ((p1 - p0) / d1 - (p2 - p0) / (d1 + d2) + (p2 - p1) / d2); m2 = (p2 - p1) if (i == q - 1 and not closed) else d2 * ((p2 - p1) / d2 - (p3 - p1) / (d2 + d3) + (p3 - p2) / d3)
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * m1 + (-2 * t ** 3 + 3 * t ** 2) * p2 + (t ** 3 - t ** 2) * m2)
    if not closed: out.append(P[-1:])
    return np.concatenate(out)


def rrect(x0, x1, y0, y1, r=0.05, n=5):
    p = sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)); return p.buffer(-r, join_style=2).buffer(r, quad_segs=n) if r > 0 else p


def tri(poly):
    """穴あき多角形の三角形分割"""
    Vs, Fs, n0 = [], [], 0
    for g in getattr(poly, "geoms", [poly]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-8: continue
        rs = [np.array(g.exterior.coords)[:-1]] + [np.array(q.coords)[:-1] for q in g.interiors]; v = np.concatenate(rs); f = earcut.triangulate_float64(v[:, :2], np.cumsum([len(q) for q in rs]).astype(np.uint32)).reshape(-1, 3).astype(int); Vs.append(v[:, :2]); Fs.append(f + n0); n0 += len(v)
    return (np.concatenate(Vs), np.concatenate(Fs)) if Vs else (np.zeros((0, 2)), np.zeros((0, 3), int))


def cells(poly, du, dv):
    """曲面に沿わせるために格子で切り分けて三角形にする"""
    x0, y0, x1, y1 = poly.bounds; Vs, Fs, n0 = [], [], 0; from shapely import prepare; prepare(poly)
    xs = np.arange(math.floor(x0 / du), math.ceil(x1 / du)) * du; ys = np.arange(math.floor(y0 / dv), math.ceil(y1 / dv)) * dv
    for a in xs:
        for b in ys:
            c = sbox(a, b, a + du, b + dv)
            if not poly.intersects(c): continue
            v, f = tri(c if poly.contains(c) else poly.intersection(c))
            if len(f): Vs.append(v); Fs.append(f + n0); n0 += len(v)
    return np.concatenate(Vs), np.concatenate(Fs)


def surf(g, m, fn, poly, du=.4, dv=.4, flip=False, lm=1.0, uv=None, smooth=60, grain=None):
    """平面図形 poly を fn(u,v)->(x,y,z) で曲面へ。uv 省略時は (u,v) m"""
    v, f = cells(poly, du, dv); V = np.stack(fn(v[:, 0], v[:, 1]), 1); put(g, m, V, f[:, [0, 2, 1]] if flip else f, UV=v if uv is None else uv(v), lm=lm, smooth=smooth)


def slab(g, m, poly, y0, y1, side=None, bottom=True, lm=1.0, grain="z", bev=0.0, plane="xz", nb=3, sm=30):
    """多角形を押し出した板。plane: 図形の2成分をどの軸に置くか。bev>0 で上の縁を丸める"""
    mp = {"xz": lambda p, h: np.stack([p[:, 0], h, p[:, 1]], 1), "zy": lambda p, h: np.stack([h, p[:, 1], p[:, 0]], 1), "xy": lambda p, h: np.stack([p[:, 0], p[:, 1], h], 1)}[plane]; up = np.array({"xz": [0, 1, 0], "zy": [1, 0, 0], "xy": [0, 0, 1]}[plane], float); sg = np.sign(y1 - y0) or 1; full = lambda n, h: np.full(n, float(h))
    top = poly.buffer(-bev, join_style=1) if bev else poly; v, f = tri(top); put(g, m, mp(v, full(len(v), y1)), f, N=np.tile(up * sg, (len(v), 1)), lm=lm, grain=grain)
    if bottom: v, f = tri(poly); put(g, side or m, mp(v, full(len(v), y0)), f, N=np.tile(-up * sg, (len(v), 1)), lm=lm * .5, grain=grain)
    for q in getattr(poly, "geoms", [poly]):
        for ring, ext in [(q.exterior, 1)] + [(r, 0) for r in q.interiors]:
            c = np.array(ring.coords)[:-1]; ccw = ring.is_ccw; rows = [(c, y0)]
            if bev:
                e = np.roll(c, -1, 0) - c; e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9); nn = np.stack([e[:, 1], -e[:, 0]], 1) * (1 if ccw else -1); vn = nn + np.roll(nn, 1, 0); vn /= np.maximum((vn * vn).sum(1, keepdims=True) / 2, .3); vn = vn * (1 if ext else -1)
                rows += [(c - vn * bev * (1 - math.cos(t)), y1 - sg * bev * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, nb + 1)]
            else: rows.append((c, y1))
            n = len(c); V = np.concatenate([mp(p, full(n, h)) for p, h in rows]); F = []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0), axis=1))]
            Vd = np.concatenate([mp(np.r_[p, p[:1]], full(n + 1, h)) for p, h in rows]); F = grid(len(rows), n + 1); hs = np.array([h for _, h in rows]); UV = np.stack([np.tile(L, len(rows)), np.repeat(hs, n + 1)], 1); ctr = mp(np.array([[q.representative_point().x, q.representative_point().y]]), full(1, 0))[0]
            a, b, d = Vd[F[:, 0]], Vd[F[:, 1]], Vd[F[:, 2]]; fn = np.cross(b - a, d - a); e = np.roll(c, -1, 0) - c; k = np.argmax(np.linalg.norm(e, axis=1)); e = e[k] / np.linalg.norm(e[k]); o2 = np.array([e[1], -e[0]]) * (1 if ccw else -1) * (1 if ext else -1); want = mp(o2[None], full(1, 0))[0]; s = (fn[(np.arange(len(F)) // 2) % n == k] @ want).sum()
            put(g, side or m, Vd, F if s > 0 else F[:, [0, 2, 1]], UV=UV if side is None or True else None, lm=lm, smooth=sm)


def disc(g, m, c, r, n=20, nrm=(0, -1, 0), lm=.3, uv=None):
    nrm = np.asarray(nrm, float); u = np.cross(nrm, [0, 0, 1.] if abs(nrm[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(nrm, u); a = np.arange(n) / n * 2 * np.pi; V = np.r_[[c], np.asarray(c) + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)]; F = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]); put(g, m, V, F, N=np.tile(nrm, (n + 1, 1)), lm=lm)


def lathe(g, m, prof, c=(0, 0, 0), n=24, lm=.5, T=None, smooth=40, inside=False):
    """回転体。prof: [(半径, 高さ)...] 下から上。inside=True は器のように内側を見せる"""
    prof = np.asarray(prof, float); a = np.arange(n) / n * 2 * np.pi; k = len(prof); V = np.concatenate([np.stack([np.cos(t) * prof[:, 0], prof[:, 1], np.sin(t) * prof[:, 0]], 1) for t in a]); F = grid(n, k, wrap=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); mid = V[F].mean(1) * [1, 0, 1]; F = F if ((fn * mid).sum() > 0) != inside else F[:, [0, 2, 1]]; put(g, m, V, F, UV=np.stack([np.repeat(a, k) * prof[:, 0].max(), np.tile(L, n)], 1), lm=lm, T=T, at=c, smooth=smooth)


def ribbon(g, P, nrm, w=0.011, m="stitch", off=0.0012, lm=.2):
    """縫い目。u=長さ(m)、v=幅(0..1)。nrm は面の向き(1本でも点ごとでも)"""
    P = np.asarray(P, float); N = np.broadcast_to(np.asarray(nrm, float), P.shape).copy(); N /= np.linalg.norm(N, axis=1, keepdims=True); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); S = np.cross(T, N); S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = len(P)
    V = np.concatenate([P + N * off - S * w / 2, P + N * off + S * w / 2]); F = []
    for i in range(n - 1): F += [(i, i + 1, n + i + 1), (i, n + i + 1, n + i)]
    put(g, m, V, np.array(F), N=np.concatenate([N, N]), UV=np.stack([np.r_[L, L], np.r_[np.zeros(n), np.ones(n)]], 1), lm=lm)


def pad(g, m, c, size, T=None, r=0.05, crown=None, seam=True, inset=0.05, chan=0, lm=.8, seam2=True, den=.085, seg=3):
    """クッション。局所座標は 幅x・厚みy・奥行z で、+y が座面。T で向きを変える。chan>0 は縦の畝(チャンネル)の数"""
    w, t, d = size; cr = crown if crown is not None else min(.022, .3 * t); n = lambda a: max(3, int(a / den)); T = np.eye(3) if T is None else T
    if chan:
        for i in range(chan): a = -w / 2 + w * i / chan; V, F, N = rbox(a + .001, a + w / chan - .001, -t / 2, t / 2, -d / 2, d / 2, min(r, w / chan * .42), 3, (2, 1, n(d)), (0, cr, 0)); put(g, m, V, F, N, T=T, at=c, lm=lm, grain="z")
        return
    V, F, N = rbox(-w / 2, w / 2, -t / 2, t / 2, -d / 2, d / 2, r, seg, (n(w), 2, n(d)), (cr * .4, cr, cr * .4)); put(g, m, V, F, N, T=T, at=c, lm=lm, grain="z")
    if seam:
        q = np.array(rrect(-w / 2 + inset, w / 2 - inset, -d / 2 + inset, d / 2 - inset, min(.03, (min(w, d) / 2 - inset) * .8), 4).exterior.coords); q = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / .05)), endpoint=False)[:, None] for a, b in zip(q[:-1], q[1:])] + [q[-1:]]); k = lambda v, h: 1 - np.clip(np.abs(v / h), 0, 1) ** 3.2
        y = t / 2 + cr * k(q[:, 0], w / 2) * k(q[:, 1], d / 2) + .0008; ribbon(g, np.stack([q[:, 0], y, q[:, 1]], 1) @ T.T + c, T @ [0, 1, 0])
        if seam2 and t > .09:      # 側面のパイピング
            e = np.array(rrect(-w / 2 - .001, w / 2 + .001, -d / 2 - .001, d / 2 + .001, r, seg + 2 if seg == 3 else seg * 2).exterior.coords); e = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / .06)), endpoint=False)[:, None] for a, b in zip(e[:-1], e[1:])] + [e[-1:]])[:-1]; bul = cr * .4; P = np.stack([e[:, 0] + np.sign(e[:, 0]) * bul * k(e[:, 1], d / 2) * (np.abs(e[:, 0]) > w / 2 - .004), np.zeros(len(e)), e[:, 1] + np.sign(e[:, 1]) * bul * k(e[:, 0], w / 2) * (np.abs(e[:, 1]) > d / 2 - .004)], 1); tube(g, m, P @ T.T + c, .0055, 6, closed=True, lm=.15)


def bx(g, m, x0, x1, y0, y1, z0, z1, r=.008, seg=1, grain="z", lm=1.0, sub=(1, 1, 1), T=None, at=None):
    V, F, N = rbox(x0, x1, y0, y1, z0, z1, r, seg, sub); put(g, m, V, F, N, grain=grain, lm=lm, T=T, at=at)


def spot(g, m, x, y, z, r=.036):
    lathe(g, "steel", [(r + .016, 0), (r + .014, -.006), (r + .002, -.007), (r, 0)], (x, y, z), 18, lm=.15); disc(g, m + 'x', (x, y - .0015, z), r, 16, (0, -1, 0), lm=.15)
