"""27m艇の形。寸法は web/src/layout.js (data/work/layout.json) に合わせる。独自デザインで、特定の市販艇の形は写していない。
出力: data/work/yacht_parts.pkl"""
import json, math, pickle, sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from shapely.geometry import Polygon, Point, box as sbox, LineString, MultiPolygon
from shapely.ops import unary_union
from geo_common import WORK
import os
from ymesh import *
T0 = time.time(); J = json.load(open(os.path.join(WORK, "layout.json"))); Yy = J["Y"]; M, H, FD, U, LO = Yy["main"], Yy["helm"], Yy["fore"], Yy["upper"], Yy["lower"]; CEIL, LCEIL, SL = 3.62, 1.36, 3.65
hz = np.array(J["half"]); side_y = lambda z: np.interp(z, hz[:, 0], hz[:, 2]); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); lerp = lambda a, b, t: a + (b - a) * t
rng = np.random.default_rng(27)

# ================= 船体 =================
bowz = PC([-1.5, -1.1, -.5, 0, 1, 2, 3.1], [-7.0, -10.2, -11.9, -12.45, -12.98, -13.32, -13.55])
def hb(y, z):
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); s = np.clip(y / 2.3, 0, 1); s = s * s * (3 - 2 * s); zb = bowz(np.clip(y, -1.5, 3.1)); t = np.clip((-2 - z) / (-2 - zb), 0, 1); return (3.04 + .26 * s) * np.maximum(0, 1 - t ** (1.9 + .4 * s)) ** (.98 - .26 * s) - .22 * np.clip((z - 7) / 6.5, 0, 1.2) ** 2
sheer = PC([-13.6, -9, -3, 4, 8, 12.4], [2.74, 2.60, 2.48, 2.34, 2.28, 2.24]); chine = PC([-12.96, -10.5, -7.5, -4.5, 0, 5, 12.4], [.95, .34, -.38, -.76, -.82, -.80, -.55]); keel = PC([-12.96, -12, -10, -7, -2, 12.4], [.95, -.1, -1.0, -1.45, -1.62, -1.45])
def deck_y(z): z = np.asarray(z, float); return np.where(z < -4.9, FD, np.where(z > 8, M, side_y(z)))
zs = np.linspace(-12.94, 12.3, 90); ys = np.linspace(.98, float(sheer(-13.45)), 14); hull_poly = Polygon([(z, float(chine(z))) for z in zs] + [(z, float(sheer(z))) for z in np.linspace(12.3, -13.42, 60)] + [(float(bowz(y)), y) for y in ys[::-1]]).buffer(0)
MW = [rrect(.70, 2.13, .22, 1.02, .13), rrect(2.37, 3.80, .22, 1.02, .13)]; holes = unary_union(MW)
for sx in (1, -1):
    fl = sx > 0; fn = lambda z, y, o=0: (sx * (hb(y, z) + o), y, z)
    surf("hull", "hullp", fn, hull_poly.difference(holes), .30, .22, flip=fl, lm=.32, smooth=70)
    surf("hull", "xglass", lambda z, y: fn(z, y, .004), rrect(.48, 4.02, .12, 1.12, .2).difference(holes), .3, .3, flip=fl, lm=.25)          # 主寝室の窓まわりの黒い帯
    fw = Polygon([(-9.9, 1.10), (-9.2, .74), (-4.4, .54), (-3.9, .60), (-3.75, .85), (-3.95, 1.12), (-9.6, 1.22)]).buffer(-.05).buffer(.05); surf("hull", "xglass", lambda z, y: fn(z, y, .004), fw, .3, .3, flip=fl, lm=.25)
    for w in MW: surf("hull", "glass", lambda z, y: fn(z, y, -.012), w.buffer(.004), .3, .3, flip=fl, lm=.1)
    for k in range(7): surf("hull", "blk", lambda z, y: fn(z, y, .006), rrect(8.7 + k * .28, 8.88 + k * .28, .62, 1.02, .04), .4, .4, flip=fl, lm=.1)
    # 主寝室側の窓枠(深い見込み)
    for w in MW:
        c = np.array(w.exterior.coords)[:-1]; n = len(c); o = hb(c[:, 1], c[:, 0]) - .014; V = np.concatenate([np.stack([sx * o, c[:, 1], c[:, 0]], 1), np.stack([np.full(n, sx * 2.53), .62 + (c[:, 1] - .62) * 1.10, (c[:, 0] - 2.25) * 1.05 + 2.25], 1)]); F = np.array([q for i in range(n) for q in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]); cen = V.mean(0); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); s = (nn * (cen - q.mean(1)))[:, 1:].sum(); put("low", "panel", V, F if s > 0 else F[:, [0, 2, 1]], lm=.7, smooth=50)
        V = np.concatenate([np.stack([sx * (o + d), c[:, 1], c[:, 0]], 1) for d in (0, .019)]); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); s = (nn * (V.mean(0) - q.mean(1)))[:, 1:].sum(); put("low", "blk", V, F if s > 0 else F[:, [0, 2, 1]], lm=.2, smooth=50)      # 外板との間の黒い縁
    # 舷側の内側と笠木
    zi = np.linspace(-13.0, 12.3, 80); inner = Polygon([(z, float(deck_y(z)) - .03) for z in zi] + [(z, float(sheer(z)) - .01) for z in zi[::-1]]); surf("ext", "gel", lambda z, y: (sx * np.maximum(hb(np.maximum(y, 2.0), z) - .13, .02), y, z), inner, .35, .12, flip=not fl, lm=.55, smooth=70)      # 高さの刻みは下の舳先と同じにする。違うと、つなぎ目に段差ができる
    zi_ = np.linspace(-13.42, -13.0, 22); tip = Polygon([(z, float(deck_y(z)) - .03) for z in zi_] + [(z, float(sheer(z)) - .01) for z in zi_[::-1]]); surf("ext", "gel", lambda z, y: (sx * np.maximum(hb(np.maximum(y, 2.0), z) - .13, 0), y, z), tip, .03, .12, flip=not fl, lm=.55, smooth=70)      # 舳先まで。左右の壁が中央で合わさる
    P = np.stack([sx * (hb(sheer(zi), zi) - .06), sheer(zi) + .012, zi], 1); P = np.r_[[[sx * .02, float(sheer(-13.4)) + .012, -13.44]], P]; a = np.linspace(0, np.pi, 7); prof = np.r_[np.stack([.095 * np.cos(a), .028 * np.sin(a)], 1), [[-.095, -.03], [.095, -.03]]]; V, F, UV = sweep(P, prof); put("ext", "gel", V, F, UV=UV, lm=.4)
    zz = np.linspace(-12.6, 12.25, 90); yy = 1.18 + .35 * ss(-2, -12.5, zz); P = np.stack([sx * (hb(yy, zz) + .012), yy, zz], 1); V, F, UV = sweep(P, circle(.045, 12)); put("hull", "gel", V, F, UV=UV, lm=.5); V, F, UV = sweep(P + [sx * .04, 0, 0], circle(.014, 8)); put("hull", "steel", V, F, UV=UV, lm=.3)
    # 船底
    zb = np.linspace(-12.945, 12.3, 60); g = [];      # 上の縁は舷側の裏へ少し重ね、合わせ目から向こうが見えないようにする
    for z in zb: yc, yk = float(chine(z)), float(keel(z)); xc = float(hb(yc, z)); t = np.linspace(0, 1, 8); r = np.stack([sx * xc * (1 - t), yc + (yk - yc) * (t ** .9), np.full(8, z)], 1); r[0] += [-sx * min(.004, xc), .015, 0]; g.append(r)
    V = np.concatenate(g); F = grid(60, 8); put("hull", "hullp", V, F if sx > 0 else F[:, [0, 2, 1]], lm=.08, smooth=60)
yt = np.linspace(-.55, M - .003, 9); tr = Polygon([(float(hb(y, 12.3)), y) for y in yt] + [(-float(hb(y, 12.3)), y) for y in yt[::-1]]); slab("hull", "gel", tr, 12.18, 12.3, plane="xy", lm=.4)
slab("hull", "hullp", Polygon([(2.8, -.55), (0, -1.45), (-2.8, -.55)]), 12.18, 12.3, plane="xy", lm=.1)
for sx in (1, -1): bx("ext", "gel", *sorted((sx * 3.0, sx * 3.13)), M - .1, 2.25, 12.2, 12.304, .02, 2, lm=.4)
slab("ext", "gel", rrect(-2.95, 2.95, 12.25, 13.5, .3), .27, .40, bev=.03, lm=.5); slab("ext", "teak", rrect(-2.82, 2.82, 12.36, 13.38, .22), .40, .418, bev=.006, bottom=False)
for (a, b, c, d) in ((-.95, 1.98, .55, 1.48),): 
    q = np.array(rrect(a, b, c, d, .1).exterior.coords); ribbon("hull", np.stack([q[:, 0], q[:, 1], np.full(len(q), 12.3)], 1), (0, 0, 1), .012, "seam", .002)
put("hull", "name", [[-.35, .86, 12.306], [1.35, .86, 12.306], [1.35, 1.24, 12.306], [-.35, 1.24, 12.306]], [[0, 1, 2], [0, 2, 3]], N=np.tile([0, 0, 1.], (4, 1)), UV=[[0, 0], [1, 0], [1, 1], [0, 1]], lm=.3)
for sx in (1, -1):       # 海へ降りる段
    for k in range(4): y = M - .28 * (k + 1); z = 12.32 + k * .2; bx("ext", "gel", *sorted((sx * 2.12, sx * 2.9)), y - .1 if k < 3 else .4, y, z - .02, z + .24, .02, 2, lm=.4); bx("ext", "teak", *sorted((sx * 2.17, sx * 2.85)), y, y + .012, z + .01, z + .21, .004)

# ================= 甲板 =================
xs_ = lambda z: np.where(np.asarray(z) > -3.4, 2.05, lerp(2.05, 1.80, np.clip((-3.4 - np.asarray(z)) / 1.35, 0, 1))); xp_ = lambda z: -np.where(np.asarray(z) > -3.6, 2.70, lerp(2.70, 2.47, np.clip((-3.6 - np.asarray(z)) / 1.15, 0, 1)))
D_ = lambda z: hb(2.0, z) - .13
slab("ext", "teak", Polygon([(float(D_(z)), z) for z in np.linspace(8.02, 12.2, 9)] + [(-float(D_(z)), z) for z in np.linspace(12.2, 8.02, 9)]), M - .05, M, bottom=False)
for sx, xi in ((1, lambda z: float(xs_(z)) + .035), (-1, lambda z: -float(xp_(z)) + .035)):       # 内側の縁は、前へ細くなる外壁に沿わせる
    zc = np.linspace(-4.88, 8.02, 40); pg = Polygon([(sx * xi(z), z) for z in zc] + [(sx * float(D_(z)), z) for z in zc[::-1]]).buffer(0); surf("ext", "teak", lambda x, z: (x, side_y(z), z), pg, 1.0, .4, flip=True, uv=lambda v: v[:, ::-1], lm=1 if sx > 0 else .4)
zc = np.r_[np.linspace(-13.40, -12.95, 16)[:-1], np.linspace(-12.95, -4.88, 40)]; slab("ext", "teak", Polygon([(float(max(D_(z), .001)), z) for z in zc] + [(-float(max(D_(z), .001)), z) for z in zc[::-1]]).buffer(0), FD - .05, FD, bottom=False)

# ================= 主甲板の壁と窓 =================
# 風防の曲面(壁の前の縁もこれに沿わせる)
Tp = smooth_path([(-2.62, 3.62, -3.50), (-2.2, 3.64, -3.84), (-.3, 3.66, -4.02), (1.65, 3.64, -3.80), (2.0, 3.62, -3.45)], .08); Bp = smooth_path([(-2.47, 2.73, -4.75), (-2.0, 2.72, -5.18), (-.33, 2.71, -5.42), (1.4, 2.72, -5.16), (1.80, 2.73, -4.75)], .08)
rs = lambda P, s: np.stack([np.interp(s, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] / np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), P[:, k]) for k in range(3)], 1)
def ws(u, v, o=0): a, b = rs(Tp, u), rs(Bp, u); p = b + (a - b) * np.asarray(v)[:, None]; bul = np.sin(np.pi * np.asarray(v)) * .045; return np.stack([p[:, 0], p[:, 1] + bul * .7 + o * .75, p[:, 2] - bul - o * .6], 1)
wallp = lambda u: Polygon([(8.0, 1.335), (8.0, 3.66), (-3.45, 3.66)] + [(float(q[2]), float(q[1])) for q in ws(np.full(24, u), np.linspace(1, 0, 24))] + [(-4.75, 1.335)])      # 下端は寝室の天井板より上
WS = [rrect(4.55, 7.62, 2.12, 3.48, .07), rrect(.30, 4.25, 2.34, 3.48, .07), Polygon([(-.05, 2.58), (-.05, 3.48), (-3.28, 3.48), (-4.22, 2.80), (-4.22, 2.58)]).buffer(-.06).buffer(.06)]
WP = [rrect(3.78, 7.62, 2.18, 3.48, .07), rrect(.82, 2.78, 2.66, 3.48, .07), Polygon([(.45, 2.58), (.45, 3.48), (-3.28, 3.48), (-4.22, 2.80), (-4.22, 2.58)]).buffer(-.06).buffer(.06)]
KZ = np.arange(-6, 9.01, .5); on_ = lambda g: lambda z: np.interp(z, KZ, g(KZ))      # 壁の面は0.5mごとの折れ線。窓枠も同じ折れ線に沿わせる
def along(ring):
    """窓の輪郭に、壁の折れ目での点を足す"""
    c = np.array(ring.coords); o = [c[:1]]
    for a, b in zip(c[:-1], c[1:]): t = np.sort([(k - a[0]) / (b[0] - a[0]) for k in KZ if min(a[0], b[0]) + 1e-6 < k < max(a[0], b[0]) - 1e-6]); o += [a + (b - a) * np.array(t)[:, None]] if len(t) else []; o.append(b[None])
    return np.concatenate(o)
for sx, xf, W in ((1, on_(xs_), WS), (-1, on_(xp_), WP)):
    fl = sx > 0; hol = unary_union(W); o = .05; wp = wallp(1. if fl else 0.)
    surf("sal", "panel", lambda z, y: (xf(z) - sx * o, y, z), wp.difference(hol), .5, .6, flip=not fl); surf("ext", "gel", lambda z, y: (xf(z) + sx * o, y, z), wp.difference(hol), .5, .6, flip=fl, lm=.5)
    c = along(LineString([(float(q[2]), float(q[1])) for q in ws(np.full(24, 1. if fl else 0.), np.linspace(1, 0, 24))])); x = xf(c[:, 0]); m_ = len(c); V = np.concatenate([np.stack([x - sx * o, c[:, 1], c[:, 0]], 1), np.stack([x + sx * o, c[:, 1], c[:, 0]], 1)]); F = np.array([q for k in range(m_ - 1) for q in ((k, k + 1, m_ + k + 1), (k, m_ + k + 1, m_ + k))]); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); put("ext", "gel", V, F if (nn @ [0, .6, -.8]).sum() > 0 else F[:, [0, 2, 1]], lm=.6, smooth=70)      # 風防に接する壁の小口
    band = Polygon([(7.86, 2.0), (7.86, 3.57), (-3.42, 3.57), (-4.52, 2.80), (-4.52, 2.44), (-.2, 2.44), (.1, 2.0)]).buffer(-.05).buffer(.05); surf("ext", "xglass", lambda z, y: (xf(z) + sx * (o + .004), y, z), band.difference(hol), .5, .6, flip=fl, lm=.3)
    for w in W:
        c = along(w.exterior)[:-1]; n = len(c); x = xf(c[:, 0]); V = np.concatenate([np.stack([x - sx * o, c[:, 1], c[:, 0]], 1), np.stack([x + sx * (o + .004), c[:, 1], c[:, 0]], 1)]); F = np.array([q for i in range(n) for q in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); F = F if (nn * (V.mean(0) - q.mean(1)))[:, 1:].sum() > 0 else F[:, [0, 2, 1]]; put("sal", "panel", V, F, lm=.8, smooth=50)
        surf("glass", "glass", lambda z, y: (xf(z) + sx * .022, y, z), w.buffer(.004), .5, .6, flip=fl, lm=.1)
        fr = w.buffer(.05, join_style=1).difference(w.buffer(-.002))       # 窓枠: 室内は木、面は1.8cm浮かせる
        for a, b, mt, gg in ((o, o + .018, "walnut", "sal"),):
            surf(gg, mt, lambda z, y: (xf(z) - sx * b, y, z), fr, .5, .6, flip=not fl, lm=.6)
            for ring in (w.buffer(.05, join_style=1).exterior, w.buffer(-.002).exterior):
                c = along(ring); m_ = len(c); x = xf(c[:, 0]); V = np.concatenate([np.stack([x - sx * a, c[:, 1], c[:, 0]], 1), np.stack([x - sx * b, c[:, 1], c[:, 0]], 1)]); F = grid(2, m_); cen = np.array([0, w.centroid.y, w.centroid.x]); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); out = ((q.mean(1) - cen) * nn)[:, 1:].sum() > 0; want = ring is not None and ring.length > w.exterior.length; put(gg, mt, V, F if out == want else F[:, [0, 2, 1]], lm=.3)
        z0, _, z1, _ = w.bounds
        if z1 - z0 > 2.8:           # 細い中桟
            for zz in ([lerp(z0, z1, .5)] if z0 > 0 else [lerp(z0, z1, .62)]): y0 = w.bounds[1]; bx("sal", "blk", *sorted((float(xf(zz)) - sx * .03, float(xf(zz)) + sx * .035)), y0, 3.48, zz - .022, zz + .022, .005, 1, lm=.3)
# 屋根と操縦席の上の丸い庇
roof = Polygon([(-2.88, 1.3), (-2.88, -3.45), (-2.62, -3.86), (-2.0, -4.08), (-.3, -4.2), (1.45, -4.06), (2.0, -3.8), (2.2, -3.3), (2.2, 1.3)]).buffer(.03); slab("ext", "gel", roof, 3.60, 3.73, bev=.05, lm=.6)
nu, nv = 25, 21; V = []
for i in range(nv):
    t = i / (nv - 1); z = lerp(-.96, -3.93, t); xl, xr = lerp(-2.42, -2.25, t), min(lerp(2.42, 1.62, t), 2.17);      # 右端は屋根の上に収める
    yc = 3.72 + .72 * (1 - t) ** 1.45; ye = 3.70
    for j in range(nu): u = -1 + 2 * j / (nu - 1); V.append(((xl + xr) / 2 + (xr - xl) / 2 * u, ye + (yc - ye) * (1 - abs(u) ** 3.4), z - .18 * (1 - u * u) * t))
F = grid(nv, nu)[:, [0, 2, 1]]; put("ext", "gel", V, F, lm=.8, smooth=70)
# 風防
def vt(u, y=3.59):      # 風防が天井の高さ y に届く所。上の黒い縁をここにそろえ、天井を硝子まで張る
    v = np.linspace(.6, 1, 60); return np.array([np.interp(y, ws(np.full(60, q), v)[:, 1], v) for q in np.atleast_1d(u)])
PN = [Polygon([(a, .045), (b, .045)] + [(q, float(vt(q)[0]) - .034) for q in np.linspace(b, a, 18)]) for a, b in ((.012, .352), (.368, .632), (.648, .988))]
for q in PN: surf("glass", "glass", lambda u, v: ws(u, v).T, q, .03, .19, flip=False, lm=.1, uv=lambda v: v * [5, 1.6])
fr = sbox(0, 0, 1, 1).difference(unary_union([q.buffer(-.004) for q in PN]))
for q in PN + [None]:      # 枠の厚み(硝子の四辺と、外まわり)
    c = np.array((q.buffer(-.004) if q is not None else sbox(0, 0, 1, 1)).exterior.coords); c = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, int(np.ceil(np.linalg.norm(b - a) / .05))), endpoint=False)[:, None] for a, b in zip(c[:-1], c[1:])]); m_ = len(c); V = np.concatenate([ws(c[:, 0], c[:, 1], -.014), ws(c[:, 0], c[:, 1], .014)]); F = np.array([t for i in range(m_) for t in ((i, (i + 1) % m_, m_ + (i + 1) % m_), (i, m_ + (i + 1) % m_, m_ + i))]); t = V[F]; nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); put("sal", "blk", V, F if ((nn * (V.mean(0) - t.mean(1))).sum() > 0) == (q is not None) else F[:, [0, 2, 1]], lm=.2, smooth=40)
surf("ext", "blk", lambda u, v: ws(u, v, .014).T, fr, .03, .2, flip=True, lm=.25); surf("sal", "blk", lambda u, v: ws(u, v, -.014).T, fr, .03, .2, lm=.4)
for s in (.36, .64): P = ws(np.full(12, s), np.linspace(.02, .98, 12), -.02); V, F, UV = sweep(P, rrect(-.032, .032, -.03, .03, .012, 3).exterior.coords[:-1]); put("sal", "dark", V, F, UV=UV, lm=.3)
for s in (.10, .43, .72):      # ワイパー(下端に格納)
    P = ws(np.linspace(s, s + .17, 14), np.linspace(.075, .10, 14), .030); tube("ext", "blk", P, .007, 6, lm=.1); P = ws(np.linspace(s + .17, s + .06, 9), np.linspace(.01, .095, 9), .045); tube("ext", "blk", P, .009, 6, lm=.1)
sh = [(-.33 + (p[0] + .33) * 1.02, p[2] + .05) for p in Bp];      # 両端は壁の中へ少し入れ、下の白い台が見えないようにする
slab("sal", "dark", Polygon([(-2.42, -4.12), (-1.0, -4.12), (-1.0, -4.50), (1.88, -4.50)] + sh[::-1]).buffer(0), 2.70, 2.735, lm=1)
bx("ext", "gel", -2.52, 1.85, FD - .05, 2.70, -5.95, -4.45, .14, 4, lm=.6, sub=(4, 1, 2))
slab("ext", "gel", Polygon([(p[0] * 1.02, p[2] - .03) for p in Bp] + [(1.86, -4.6), (-2.52, -4.6)]).buffer(.02), 2.66, 2.715, bev=.02, lm=.4)
# 船尾側のガラス壁
for xe in (float(xs_(8.0)), float(xp_(8.0))): bx("ext", "gel", xe - .0505, xe + .0505, M - .01, 3.655, 7.988, 8.002, .001, 1, lm=.4)      # 側壁の小口
z8 = 8.0; bx("sal", "blk", -2.74, 2.06, 3.55, 3.66, z8 - .05, z8 + .05, .006, lm=.4); bx("sal", "steel", -2.72, 2.04, M - .02, M + .012, z8 - .035, z8 + .075, .004, lm=.3)
for x in (-2.70, -.585, .975, 2.028): bx("sal", "blk", x - .03, x + .03, M, 3.56, z8 - .035, z8 + .035, .006, lm=.4)
for a, b in ((-2.67, -.615), (1.005, 2.0)): slab("glass", "glass", rrect(a, b, M + .012, 3.55, .0), z8 - .006, z8 + .006, plane="xy", lm=.1, bottom=True)
X0d, X1d = J["DOOR"]["saloon"]["x0"], J["DOOR"]["saloon"]["x1"]; zd = z8 + .055
for x in (X0d + .028, X1d - .028): bx("d_saloon", "blk", x - .028, x + .028, M + .012, 3.55, zd - .018, zd + .018, .005, lm=.5)
for y0, y1 in ((M + .012, M + .075), (3.49, 3.55)): bx("d_saloon", "blk", X0d + .05, X1d - .05, y0, y1, zd - .018, zd + .018, .005, lm=.5)
slab("d_saloon", "glass", sbox(X0d + .05, M + .07, X1d - .05, 3.495), zd - .005, zd + .005, plane="xy", lm=.1)
for s in (-1, 1): tube("d_saloon", "steel", [(X1d - .09, M + .8, zd + s * .02), (X1d - .09, M + .8, zd + s * .06), (X1d - .09, M + 1.35, zd + s * .06), (X1d - .09, M + 1.35, zd + s * .02)], .011, 8, lm=.3)
# 主甲板の天井(テラス・外通路の上)と二階の床
UPo = Polygon([(-2.35, -1.12), (2.35, -1.12), (3.05, 1.0), (3.05, 11.72), (-3.05, 11.72), (-3.05, 1.0)]).buffer(-.35).buffer(.35, quad_segs=8); well = sbox(-3.2, 8.58, -2.03, 11.36); wl = sbox(-2.96, 8.58, -2.03, 11.36)
slab("up", "teak", UPo.buffer(-.07).difference(wl), U - .02, U, bottom=False); slab("ext", "gel", UPo.buffer(.02).difference(wl), U - .02, SL, side="gel", bottom=False, lm=.7)
c = [(-2.96, 8.58), (-2.03, 8.58), (-2.03, 11.36), (-2.96, 11.36)]
for (a, b), (d, e) in zip(c, c[1:] + c[:1]): bx("ext", "gel", min(a, d) - .012, max(a, d) + .012, SL - .01, U + .012, min(b, e) - .012, max(b, e) + .012, .006, lm=.4)
oc = np.array(UPo.exterior.coords)[:-1]; oc = oc[::-1] if UPo.exterior.is_ccw else oc; oc = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, int(np.linalg.norm(b - a) / .22)), endpoint=False)[:, None] for a, b in zip(oc, np.roll(oc, -1, 0))]); e = np.roll(oc, -1, 0) - np.roll(oc, 1, 0); nrm = np.stack([-e[:, 1], e[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); nrm *= np.sign((nrm * (oc - [0, 5])).sum(1).mean())
top = 4.24 + .22 * ss(1.4, -.9, oc[:, 1]) - .27 * ss(8.6, 11.2, oc[:, 1]); rows = [(-.07, lambda t: 0 * t + SL + .012), (-.07, lambda t: 0 * t + 3.532), (-.058, lambda t: 0 * t + 3.52), (.0, lambda t: 0 * t + 3.52), (.055, lambda t: 0 * t + 3.60), (.10, lambda t: 0 * t + 3.80), (.085, lambda t: t - .10), (.06, lambda t: t - .03), (.02, lambda t: t), (-.04, lambda t: t), (-.075, lambda t: t - .025), (-.085, lambda t: t - .08), (-.085, lambda t: 0 * t + U - .01)]
up_ = np.array([roof.buffer(-.04).contains(Point(*q)) for q in oc + nrm * .1])      # 船室の屋根の上に載る所では、縁を屋根板の中で止める
for mt, a, b in (("gel", 0, 11), ("panel", 10, 13)):      # 最初の3段は、下から見える内側の折り返し
    V = np.concatenate([np.stack([oc[:, 0] + nrm[:, 0] * o, np.where(up_, np.maximum(f(top), 3.66), f(top)), oc[:, 1] + nrm[:, 1] * o], 1) for o, f in rows[a:b]]); n = len(oc); F = np.array([q for r in range(b - a - 1) for i in range(n) for q in ((r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n), (r * n + i, (r + 1) * n + (i + 1) % n, (r + 1) * n + i))]); q = V[F]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); k = np.arange(len(F)) // (n * 2) == (3 if a == 0 else 0); want = np.stack([nrm[:, 0], 0 * nrm[:, 0], nrm[:, 1]], 1)[np.repeat(np.arange(n), 2)] * (1 if a == 0 else -1); F = F if (nn[k] * want).sum() > 0 else F[:, [0, 2, 1]]; put("ext" if a == 0 else "up", mt, V, F, lm=.6, smooth=60)
# 二階の手すりと風よけ
rp = np.stack([oc[:, 0] - nrm[:, 0] * .02, np.full(len(oc), U + 1.0), oc[:, 1] - nrm[:, 1] * .02], 1); k = np.flatnonzero(oc[:, 1] > .8); st = k[np.argmax(np.diff(np.r_[k[-1] - len(oc), k]))]; idx = [(st + i) % len(oc) for i in range(len(k))]; tube("up", "steel", rp[idx], .021, 10); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rp[idx], axis=0), axis=1))]
for s in np.linspace(.0, L[-1], int(round(L[-1] / 1.18)) + 1): i = idx[int(np.argmin(np.abs(L - s)))]; tube("up", "steel", [(rp[i][0], top[i] - .02, rp[i][2]), rp[i]], .014, 8)
mid = rp[idx].copy(); mid[:, 1] = (top[idx] + U + 1.0) / 2; tube("up", "steel", mid, .006, 6)
k = np.flatnonzero(oc[:, 1] < 1.35); st = k[np.argmax(np.diff(np.r_[k[-1] - len(oc), k]))]; idx = [(st + i) % len(oc) for i in range(len(k))]; B0 = np.stack([oc[idx, 0], top[idx] - .01, oc[idx, 1]], 1); hgt = .46 * np.sin(np.pi * np.clip(np.linspace(0, 1, len(idx)), .06, .94)) ** .35; T1 = B0 + np.stack([-nrm[idx, 0] * .16, hgt, -nrm[idx, 1] * .16], 1); V = np.concatenate([B0, T1]); F = grid(2, len(idx)); put("glass", "tint", V, F, lm=.1, smooth=70, UV=np.concatenate([B0[:, [0, 1]], T1[:, [0, 1]]])); tube("up", "steel", T1, .009, 6)
# 上部構造を支える斜めの板(船尾側の両舷)
for sx in (1, -1):
    pg = Polygon([(7.35, 2.2), (8.15, 2.2), (9.35, 3.58), (8.35, 3.58)]).buffer(-.05).buffer(.05) if sx > 0 else Polygon([(7.9, 2.0), (8.35, 2.2), (9.35, 3.58), (7.9, 3.58)]).buffer(-.04).buffer(.04); x = sx * 3.10; slab("ext", "gel", pg, x - .045, x + .045, plane="zy", bev=.02, lm=.4)
    x = sx * 3.02; tube("ext", "steel", [(x, 2.2, 11.35), (x, 3.62, 11.35)], .030, 12)

# ================= 手すり(主甲板) =================
for sx in (1, -1):
    for za, zb_ in (((8.25, 12.1),) if sx < 0 else ((-12.75, 12.1),)) + (((-12.75, -5.0),) if sx < 0 else ()):
        zz = np.linspace(za, zb_, int((zb_ - za) / .3) + 2); P = np.stack([sx * (hb(2.3, zz) - .075), deck_y(zz) + 1.02 - .1 * ss(-11, -12.7, zz), zz], 1); tube("ext", "steel", P, .019, 10); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for s in np.linspace(.012, L[-1] - .012, int(round(L[-1] / 1.25)) + 1): p = [np.interp(s, L, P[:, k]) for k in range(3)]; tube("ext", "steel", [(p[0], float(sheer(p[2])), p[2]), p], .013, 8)
P = np.array([[hb(2.3, -12.75) - .075, FD + .92, -12.75], [.55, FD + .90, -13.05], [0, FD + .90, -13.12], [-.55, FD + .90, -13.05], [-(hb(2.3, -12.75) - .075), FD + .92, -12.75]], float); tube("ext", "steel", P, .019, 10, sm=.1)
# 船首: 揚錨機、クリート、ハッチ、錨
bx("ext", "gel", -.5, .5, FD, FD + .1, -11.85, -11.05, .03, 2, lm=.5); lathe("ext", "steel", [(.17, 0), (.17, .08), (.1, .1), (.09, .2), (.15, .24), (.15, .3), (0, .31)], (.16, FD + .1, -11.4), 24); lathe("ext", "steel", [(.12, 0), (.12, .12), (.13, .13), (.13, .16), (0, .17)], (-.2, FD + .1, -11.4), 24)
cp = lambda t: np.array([.16 * (1 - t), FD + .185 - .068 * t - .05 * math.sin(math.pi * t), lerp(-11.55, -13.06, t)])
for i in range(36):      # 錨鎖: 長さ7cmの輪を、1つおきに90度ひねってつなぐ
    a, b = cp(i / 36), cp((i + 1) / 36); d = (b - a) / np.linalg.norm(b - a); s = np.cross([0, 1, 0], d); s /= np.linalg.norm(s); w = s if i % 2 else np.cross(d, s); g_ = np.linspace(-np.pi / 2, np.pi / 2, 5)
    tube("ext", "steel", [(a + b) / 2 + d * (.012 + .016 * math.cos(q)) + w * .016 * math.sin(q) for q in g_] + [(a + b) / 2 - d * (.012 + .016 * math.cos(q)) - w * .016 * math.sin(q) for q in g_], .007, 5, closed=True, lm=.08)
bx("ext", "steel", -.09, .09, FD + .02, FD + .1, -13.5, -12.6, .02, 2, lm=.3)
with tint("9aa0a4"): slab("ext", "solid", Polygon([(-.05, -.9), (.05, -.9), (.07, -.1), (.36, .12), (.30, .2), (0, .06), (-.30, .2), (-.36, .12), (-.07, -.1)]).buffer(.01), -.03, .03, plane="xy", lm=.2) if False else None
for x, z in ((1.55, -10.9), (-1.55, -10.9), (2.72, -5.6), (-2.72, -5.6), (2.92, 2.2), (2.86, 11.0), (-2.86, 11.0)):
    y = float(deck_y(z)); s = np.sign(x); tube("ext", "steel", [(x, y + .075, z - .16), (x, y + .085, z), (x, y + .075, z + .16)], .016, 8); [tube("ext", "steel", [(x, y, z + q), (x, y + .08, z + q)], .014, 8) for q in (-.05, .05)]
slab("ext", "steel", rrect(-.36, .36, -7.62, -6.98, .06), FD, FD + .018, bev=.006, lm=.3); slab("ext", "xglass", rrect(-.32, .32, -7.58, -7.02, .04), FD + .018, FD + .024, bottom=False, lm=.3)
# 船首のベンチとマット
bx("ext", "gel", -1.4, 1.4, FD, FD + .27, -6.72, -5.92, .04, 2, lm=.6, sub=(3, 1, 1))
for i in range(3): x = -1.4 + 2.8 * (i + .5) / 3; pad("ext", "outf", (x, FD + .345, -6.40), (2.8 / 3 - .012, .15, .64), r=.05); pad("ext", "outf", (x, FD + .62, -6.03), (2.8 / 3 - .012, .15, .46), T=rot("x", -76), r=.05)
bx("ext", "gel", -1.12, 1.12, FD, FD + .19, -9.9, -8.0, .05, 3, lm=.6, sub=(3, 1, 3))
for sx in (-1, 1): pad("ext", "outf", (sx * .555, FD + .265, -9.10), (1.09, .15, 1.56), r=.05, inset=.07); pad("ext", "outf", (sx * .555, FD + .30, -8.17), (1.0, .16, .30), r=.07)

# ================= 船尾テラス =================
bx("ext", "gel", -1.0, 2.05, M, M + .27, 11.40, 12.18, .03, 2, lm=.6, sub=(3, 1, 1)); bx("ext", "gel", -1.0, 2.05, M, M + .80, 12.04, 12.2, .05, 3, lm=.6, sub=(3, 1, 1))
for i in range(3): x = -1.0 + 3.05 * (i + .5) / 3; pad("ext", "outf", (x, M + .345, 11.70), (3.05 / 3 - .012, .15, .62), r=.05); pad("ext", "outf", (x, M + .60, 12.00), (3.05 / 3 - .012, .13, .44), T=rot("x", -80), r=.05)
for x, a in ((-.62, 12), (1.72, -14)): pad("ext", "navyf", (x, M + .60, 11.83), (.42, .13, .42), T=rot("z", a) @ rot("x", -68), r=.06, seam=False)
slab("ext", "teak", rrect(-.1, 1.2, 10.15, 10.9, .09), M + .685, M + .72, bev=.012, grain="x"); 
for x in (.2, .9): lathe("ext", "steel", [(.20, 0), (.20, .012), (.05, .03), (.036, .06), (.036, .64), (.10, .685)], (x, M, 10.52), 24)
lathe("ext", "gel", [(.02, 0), (.11, .005), (.17, .05), (.19, .10), (.18, .10), (.10, .02), (0, .015)], (.55, M + .72, 10.5), 28)
with tint("e6b422"):
    for i in range(6): a = i * 1.05; lathe("ext", "solid", [(0, -.036), (.02, -.03), (.034, 0), (.02, .03), (.006, .042), (0, .044)], (.55 + .08 * math.cos(a) * (i < 5), M + .775 + .045 * (i == 5), 10.5 + .08 * math.sin(a) * (i < 5)), 12, T=rot("x", 80) @ rot("z", 50 * i), lm=.3)
bx("ext", "gel", -1.73, -1.17, M, M + .5, 8.17, 8.58, .02, 2, lm=.5); 
for i in range(150):       # 鉢植えのオリーブ
    a, b = rng.uniform(0, 6.283), rng.random(); r = .27 * math.sqrt(rng.random()); p = np.array([-1.45 + r * math.cos(a), M + .52 + .42 * b ** .8, 8.375 + r * .72 * math.sin(a)]); Q = rot("y", rng.uniform(0, 360)) @ rot("x", rng.uniform(20, 100)); put("ext", "leaf", np.array([[-.011, 0, 0], [0, .004, .03], [.011, 0, 0], [0, .004, -.035]]), np.array([[0, 1, 2], [0, 2, 3]]), T=Q, at=p, UV=np.array([[0, .5], [.5, 1], [1, .5], [.5, 0]]), lm=.25)
for a, b in ((2.06, 3.04), (-3.04, -1.02)):       # 船尾の開き戸
    tube("ext", "steel", [(a + .02, M + .02, 12.13), (a + .02, M + .95, 12.13), (b - .02, M + .95, 12.13), (b - .02, M + .02, 12.13)], .017, 8); slab("glass", "glass", rrect(a + .06, b - .06, M + .1, M + .87, .03), 12.125, 12.135, plane="xy", lm=.1)
for x in (-1.2, .6, 2.3):
    for z in (9.35, 10.95): spot("ext", "lampD", x, SL - .002, z)
for z in (6.6, 3.6, .6): spot("ext", "lampD", 2.62, SL - .002, z)
# 屋上への外階段(踏み板10枚)
n = 10; rise, run = (U - M) / n, (11.25 - 8.6) / n
for i in range(n - 1): y = M + rise * (i + 1); z1 = 11.25 - run * i; bx("ext", "teak", -2.93, -2.08, y - .05, y, z1 - run - .03, z1 + .015, .012, 2, grain="x"); bx("ext", "lampD", -2.8, -2.2, y - .058, y - .051, z1 - run + .01, z1 - run + .025, .002, lm=.1)
for x in (-2.965, -2.055): pg = Polygon([(11.36, M + .02), (11.36, M + .20), (8.55, U + .03), (8.55, U - .22)]); slab("ext", "gel", pg, x - .02, x + .02, plane="zy", bev=.008, lm=.5)
tube("ext", "steel", [(-2.045, M + .05, 11.2), (-2.045, M + .98, 11.2), (-2.045, U + .92, 8.75), (-2.045, U + .92, 8.62)], .019, 10); [tube("ext", "steel", [(-2.045, M + rise * k + .1, 11.25 - run * k), (-2.045, float(np.interp(11.25 - run * k, [8.75, 11.2], [U + .92, M + .98])) - .008, 11.25 - run * k)], .012, 8) for k in (2, 4, 6, 8)]

# ================= 屋上 =================
tube("up", "steel", [(-2.045, U, 11.36), (-2.045, U + 1.0, 11.36), (-2.045, U + 1.0, 8.62), (-2.045, U, 8.62)], .019, 10); tube("up", "steel", [(-2.045, U + 1.0, 11.38), (-2.93, U + 1.0, 11.38)], .019, 10)
slab("glass", "glass", rrect(8.70, 11.28, U + .07, U + .94, .03), -2.05, -2.04, plane="zy", lm=.1)
P = [(-2.44, -.72), (2.44, -.72), (2.36, -1.0), (-2.36, -1.0)]; slab("up", "gel", Polygon(P).buffer(.03), U, U + .56, bev=.03, lm=.7); slab("up", "dark", Polygon([(-2.3, -.76), (2.3, -.76), (2.25, -.98), (-2.25, -.98)]).buffer(.01), U + .56, U + .585, bev=.01)
def sofa_z(g, m, x0, x1, z0, z1, y, k, back=-1, hs=.44, hb_=.80, arm=True, base="gel", armm=None):
    """前後に長いソファ。back=-1 なら背が左舷側"""
    bx(g, base, x0 + .03, x1 - .03, y, y + hs - .19, z0 + .02, z1 - .02, .02, 2, lm=.7, sub=(1, 1, 3)); a = .17 if arm else 0; w = (z1 - z0 - 2 * a) / k; xb = x0 if back < 0 else x1; s = -back; bt = .17
    if arm: [pad(g, armm or m, ((x0 + x1) / 2, y + (hs + .16) / 2, z), (abs(x1 - x0) - .01, hs + .16, a - .01), r=.05, crown=.004, seam=False) for z in (z0 + a / 2, z1 - a / 2)]
    for i in range(k):
        z = z0 + a + w * (i + .5); sd = abs(x1 - x0) - bt; pad(g, m, (xb + s * (bt + sd / 2 + .005), y + hs - .10, z), (w - .008, .19, sd + .03), T=rot("y", 90), r=.055); pad(g, m, (xb + s * (bt * .5 + .02), y + hs + (hb_ - hs) / 2 + .02, z), (w - .008, bt, hb_ - hs + .10), T=rot("y", 90 * s) @ rot("x", -80 if s > 0 else -80) @ np.diag([1, 1, 1]), r=.055)
sofa_z("up", "outf", -2.88, -2.0, 3.2, 6.4, U, 3, back=-1)
for z in (4.3233, 5.2767): bx("up", "outf", -2.80, -2.775, U + .20, U + .78, z - .11, z + .11, .002, 1, lm=.3)      # 継ぎ目から後ろの光が抜けないように
for z, a in ((3.62, 10), (5.95, -12)): pad("up", "navyf", (-2.56, U + .66, z), (.42, .12, .42), T=rot("y", 90) @ rot("z", a) @ rot("x", -66), r=.06, seam=False)
slab("up", "teak", rrect(-1.45, -.75, 4.1, 5.5, .10), U + .385, U + .42, bev=.012); [lathe("up", "steel", [(.18, 0), (.18, .012), (.04, .03), (.034, .05), (.034, .34), (.09, .385)], (-1.1, U, z), 20) for z in (4.42, 5.18)]
bx("up", "teak", 1.44, 1.93, U + .06, U + 1.0, 3.14, 5.46, .012, 2, grain="y", sub=(1, 1, 3)); bx("up", "blk", 1.47, 1.9, U, U + .06, 3.18, 5.42, .004, lm=.3); slab("up", "marble", rrect(1.36, 1.99, 3.06, 5.54, .05), U + 1.0, U + 1.045, bev=.012)
for z in np.arange(3.32, 5.4, .29): bx("up", "blk", 1.434, 1.441, U + .08, U + .98, z - .003, z + .003, .001, lm=.1)
bx("up", "lampD", 1.40, 1.42, U + .985, U + .997, 3.2, 5.4, .002, lm=.1); slab("up", "gel", rrect(2.46, 2.9, 3.1, 5.5, .02).difference(Point(2.67, 4.7).buffer(.198)), U, U + .90, bottom=False); slab("up", "marble", rrect(2.42, 2.92, 3.06, 5.54, .03).difference(Point(2.67, 4.7).buffer(.19)), U + .90, U + .94, bev=.01)
for z in (3.7, 4.3, 4.9): bx("up", "steel", 2.447, 2.459, U + .14, U + .84, z - .27, z + .27, .006, 1, lm=.3); tube("up", "steel", [(2.43, U + .74, z - .2), (2.43, U + .74, z + .2)], .007, 6)
lathe("up", "steel", [(.018, -.131), (.05, -.13), (.135, -.126), (.165, -.10), (.178, -.03), (.186, 0), (.2, .004), (.206, .001)], (2.67, U + .942, 4.7), 32, inside=True); lathe("up", "blk", [(.0, -.133), (.02, -.13)], (2.67, U + .942, 4.7), 12, inside=True, lm=.1); tube("up", "steel", [(2.82, U + .94, 4.7), (2.82, U + 1.2, 4.7), (2.78, U + 1.26, 4.7), (2.68, U + 1.24, 4.7), (2.67, U + 1.18, 4.7)], .011, 8, sm=.03)
for k, z in enumerate((3.60, 4.30, 5.0)): lathe("up", "steel", [(.17, 0), (.17, .012), (.03, .03), (.022, .06), (.022, .60)], (1.04, U, z), 20); lathe("up", "outf", [(0, .60), (.16, .60), (.185, .625), (.185, .67), (.16, .70), (0, .712)], (1.04, U, z), 26, lm=.6); tube("up", "steel", [(1.04 + .13 * math.cos(a), U + .26, z + .13 * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], .008, 6, closed=True)
for x0, x1 in ((-1.9, -.55), (.55, 1.9)):         # 前方の展望席
    w = x1 - x0; bx("up", "gel", x0 + .02, x1 - .02, U, U + .26, .07, .83, .03, 2, lm=.7); pad("up", "outf", ((x0 + x1) / 2, U + .345, .36), (w - .02, .17, .60), r=.055); pad("up", "outf", ((x0 + x1) / 2, U + .64, .74), (w - .02, .15, .52), T=rot("x", -78), r=.055)
for i in range(2):      # 日光浴用ベッド
    x = .05 + 2.1 * (i + .5) / 2; bx("up", "teak", x - .5, x + .5, U + .02, U + .20, 9.52, 11.42, .02, 2); pad("up", "outf", (x, U + .28, 10.78), (.98, .13, 1.26), r=.05, inset=.07); pad("up", "outf", (x, U + .36, 9.84), (.98, .13, .74), T=rot("x", 14), r=.05, inset=.07); pad("up", "navyf", (x, U + .50, 9.66), (.56, .12, .26), T=rot("x", 14), r=.055, seam=False)
with tint("e9e2d2"): bx("up", "solid", .20, .72, U + .345, U + .385, 11.0, 11.3, .018, 3, lm=.4)
for x in (-2.75, 2.75):
    for z in (1.7, 7.4): tube("up", "steel", [(x, U, z), (x, U + 2.28, z)], .034, 14); lathe("up", "steel", [(.075, 0), (.075, .012), (.045, .03), (.036, .05)], (x, U, z), 18)
def cv(x, z, o=0): k = (z - 1.35) / 6.4; return U + 2.30 + .17 * (1 - (x / 2.95) ** 2) - .045 * np.sin(np.pi * ((k * 4) % 1)) * (1 - (x / 2.95) ** 2 * .4) + o
cvp = rrect(-2.95, 2.95, 1.35, 7.75, .12); surf("up", "canvas", lambda x, z: (x, cv(x, z), z), cvp, .295, .2, flip=True, lm=.7); surf("up", "canvas", lambda x, z: (x, cv(x, z, -.008), z), cvp, .295, .2, flip=False, lm=.8)
for k in range(5): z = 1.35 + 1.6 * k; z = min(max(z, 1.40), 7.70); xx = np.linspace(-2.93, 2.93, 24); tube("up", "steel", np.stack([xx, cv(xx, z, -.03), np.full(24, z)], 1), .016, 8); [ribbon("up", np.stack([xx, cv(xx, z + d, -.009), np.full(24, z + d)], 1), (0, -1, 0)) for d in (-.05, .05) if 1.36 < z + d < 7.74]; [ribbon("up", np.stack([xx, cv(xx, z + d, .001), np.full(24, z + d)], 1), (0, 1, 0)) for d in (-.05, .05) if 1.36 < z + d < 7.74]
for x in (-2.93, 2.93): zz = np.linspace(1.4, 7.7, 40); tube("up", "steel", np.stack([np.full(40, x), cv(x, zz, -.02), zz], 1), .014, 8)
# 後部のアーチ(レーダー・アンテナ)
ap = [(-2.98, 4.15, 8.75), (-2.92, 5.1, 8.35), (-2.72, 6.0, 7.98), (-2.2, 6.42, 7.82), (0, 6.52, 7.78), (2.2, 6.42, 7.82), (2.72, 6.0, 7.98), (2.92, 5.1, 8.35), (2.98, 4.15, 8.75)]; P = smooth_path(ap, .14); V, F, UV = sweep(P, np.array(rrect(-.055, .055, -.21, .21, .05, 4).exterior.coords)[:-1], up=(0, 0, 1)); put("up", "gel", V, F, UV=UV, lm=.5)
lathe("up", "gel", [(.05, 0), (.05, .1), (.24, .12), (.28, .2), (.28, .34), (.24, .48), (.14, .57), (0, .60)], (-1.25, 6.52, 7.8), 28, lm=.4); lathe("up", "gel", [(.04, 0), (.04, .08), (.17, .10), (.2, .16), (.2, .25), (.16, .35), (.08, .41), (0, .42)], (1.35, 6.50, 7.8), 24, lm=.4); bx("up", "gel", -.12, .12, 6.55, 6.80, 7.66, 7.94, .04, 3, lm=.4); bx("d_radar", "gel", -.62, .62, 6.82, 6.92, 7.74, 7.86, .035, 3, lm=.3)
tube("up", "steel", [(0, 6.6, 7.98), (0, 7.62, 8.02)], .02, 10); [tube("up", "gel", [(x, 6.45, 7.85), (x * 1.03, 8.5, 8.15)], .010, 6) for x in (-2.15, 2.15)]
lathe("up", "navW", [(0, 0), (.035, 0), (.035, .06), (0, .065)], (0, 7.62, 8.02), 12, lm=.1); 
for sx, m in ((-1, "navR"), (1, "navG")): bx("up", m, *sorted((sx * 2.52, sx * 2.60)), 4.02, 4.10, -.62, -.50, .012, 2, lm=.1)
bx("ext", "navW", .5, .56, 1.30, 1.36, 12.30, 12.33, .006, lm=.1)
zz = np.linspace(1.2, 10.4, 40)
for sx in (-1, 1): V, F, UV = sweep(np.stack([np.full(40, sx * 2.955), np.full(40, U + .07), zz], 1), rrect(-.006, .006, -.006, .006, 0).exterior.coords[:-1]); put("up", "lampD", V, F, UV=UV, lm=.1)
tube('ext', 'steel', [(.52, 2.34, 12.14), (.52, 3.62, 12.74)], .014, 8); lathe('ext', 'steel', [(0, 0), (.02, .01), (.022, .03), (0, .05)], (.52, 3.61, 12.735), 12)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "yacht_interior.py")).read())
# 前へ細くなる壁から、室内の部品がはみ出さないようにそろえる。壁と同じ折れ線を使い、4mmだけ壁の中へ入れてすき間をなくす
hi_, lo_ = on_(xs_), on_(xp_)
for g, m, V, N, UV, F, lm, c in PARTS:
    if g != "sal" or m in ("panel", "glass", "oak"): continue
    z = V[:, 2]; k = (z < -3.38) & (V[:, 1] < 2.93) & (V[:, 1] > 1.5); hi, lo = hi_(z) - .046, lo_(z) + .046; V[:, 0] = np.where(k, np.clip(V[:, 0], lo, hi), V[:, 0])
pickle.dump(PARTS, open(os.path.join(WORK, "yacht_parts.pkl"), "wb")); cnt = {}; 
for g, m, V, N, UV, F, lm, c in PARTS: cnt.setdefault(g, [0, 0, set()]); cnt[g][0] += len(F); cnt[g][1] += len(V); cnt[g][2].add(m)
print(f"{time.time()-T0:.1f}s", "三角形", sum(v[0] for v in cnt.values()), "頂点", sum(v[1] for v in cnt.values())); [print("  ", k, v[0], v[1], len(v[2])) for k, v in cnt.items()]
