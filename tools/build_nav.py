"""陸地ポリゴン、係留艇の配置、航行距離場、水深、波の遮蔽を作る。
出力: data/work/land.pkl, web/assets/world/nav_*.png, world.json の一部(data/work/nav.json)
"""
import json, pickle, math, sys, time
import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon, MultiPolygon, Point, box
from shapely.ops import polygonize, unary_union
from shapely import affinity, prepared, contains_xy
from PIL import Image
from geo_common import *

T0 = time.time()
WOUT = os.path.join(ASSETS, "world"); os.makedirs(WOUT, exist_ok=True)
osm = json.load(open(os.path.join(WORK, "osm.json")))
MNT = np.load(os.path.join(RAW, "mnt2.npy"), mmap_mode="r")
MNS = np.load(os.path.join(RAW, "mns2.npy"), mmap_mode="r")


def P(g): return [ll2xz(*p) for p in g]


def samp(A, x, z, res=2.0):
    i = np.clip(((np.asarray(x) - X0) / res).astype(int), 0, A.shape[1] - 1)
    j = np.clip(((np.asarray(z) - Z0) / res).astype(int), 0, A.shape[0] - 1)
    return A[j, i]


# ---- 陸地 ----
R = box(X0 - 1200, Z0, X1 + 1200, Z1 + 800)
lines = [LineString(P(w["g"])) for w in osm["coast"]]
u = unary_union(lines + [R.exterior])
polys = [p for p in polygonize(u) if p.representative_point().within(R)]
land = []
for p in polys:
    x0, z0, x1, z1 = p.bounds
    rng = np.random.default_rng(1)
    pts = []
    while len(pts) < 60:
        a = rng.uniform((x0, z0), (x1, z1), (600, 2))
        a = a[contains_xy(p, a[:, 0], a[:, 1])]
        pts += a.tolist()
        if not len(a) and p.area < 400: pts += [[p.representative_point().x, p.representative_point().y]] * 60
    pts = np.array(pts[:400])
    ins = (pts[:, 0] > X0) & (pts[:, 0] < X1) & (pts[:, 1] > Z0) & (pts[:, 1] < Z1)
    h = samp(MNT, pts[ins, 0], pts[ins, 1]) if ins.any() else np.array([0.0])
    m = np.nanmedian(h) if np.isfinite(h).any() else 0
    if m > 0.9:
        land.append(p)
land = unary_union(land).buffer(0)
print("land polys", len(getattr(land, "geoms", [land])), "area km2", round(land.area / 1e6, 2), f"{time.time()-T0:.1f}s")

# ---- 桟橋・防波堤 ----
piers, pont = [], []
for w in osm["pier"]:
    g = P(w["g"]); t = w["t"]
    if len(g) > 3 and g[0] == g[-1] and t.get("area") != "no":
        piers.append(Polygon(g).buffer(0))
    else:
        wd = float(t.get("width", 0) or 0) if str(t.get("width", "0")).replace(".", "").isdigit() else 0
        wd = wd or (3.0 if t.get("man_made") == "pier" else 7.0)
        l = LineString(g); pont.append((l, wd)); piers.append(l.buffer(wd / 2, cap_style=2))
piers = unary_union(piers).buffer(0)
solid = unary_union([land, piers]).buffer(0)
pickle.dump(dict(land=land, piers=piers), open(os.path.join(WORK, "land.pkl"), "wb"))

# ---- 係留艇: LiDARの表層で「そこに艇がいた」場所に置く ----
BERTH = None
pland, psolid = prepared.prep(land), prepared.prep(solid)


def occupied(p, d, nmax=70, half=1.0):
    """岸の点pから外向きdに、表層>0.7mが続く長さ"""
    n = np.array([-d[1], d[0]])
    s = np.arange(1.0, nmax, 1.0)
    best = 0; gap = 0; first = None
    for q in s:
        c = p + d * q
        v = [samp(MNS, c[0] + n[0] * o, c[1] + n[1] * o) for o in (-half, 0, half)]
        occ = np.nanmean([float(a) if np.isfinite(a) else 0 for a in v]) > 0.75
        if occ:
            best = q; gap = 0
            if first is None: first = q
        else:
            gap += 1
            if (first is None and q > 5) or (first is not None and gap > 2): break
    return (first or 0), best


boats = []
placed = []


def beam_of(L): return 1.05 + 0.205 * L if L < 30 else 7.2 + 0.105 * (L - 30)


def try_edge(a, b, side_check=True, lmin=6.0, lmax=62.0):
    a, b = np.array(a, float), np.array(b, float)
    e = b - a; Ln = np.hypot(*e)
    if Ln < 6: return
    e /= Ln
    for sgn in (1, -1):
        d = np.array([-e[1], e[0]]) * sgn
        mid = (a + b) / 2 + d * 3.0
        if psolid.contains(Point(*mid)): continue
        s = 2.0
        while s < Ln - 1.5:
            p = a + e * s
            f, L = occupied(p, d)
            if L < lmin:
                s += 1.5; continue
            L = min(L, lmax) - 0.5
            bm = beam_of(L)
            c = p + d * (1.2 + L / 2) + e * (bm / 2)
            ang = math.atan2(d[0], -d[1])      # 船首方位(北0, 東正): 岸から外向き
            rect = affinity.translate(affinity.rotate(box(-bm / 2, -L / 2, bm / 2, L / 2), math.degrees(ang), origin=(0, 0)), c[0], c[1])
            ok = not solid.intersects(rect.buffer(-0.4)) and not any(rect.buffer(-0.25).intersects(q) for q in placed if q.distance(rect) < 1)
            if ok:
                boats.append(dict(x=round(c[0], 1), z=round(c[1], 1), h=round(math.degrees(ang) % 360, 1), L=round(L, 1), B=round(bm, 2)))
                placed.append(rect); s += bm + 0.7
            else:
                s += 1.5


# 浮桟橋(先) → 岸壁(後)。防波堤の外側など、係留しない辺は除外する
HARB = [box(4150, -3760, 5050, -3040), box(3560, -2760, 4320, -2250), box(-2850, -900, -2350, -150), box(-2960, 1330, -2600, 1830), box(-5110, 460, -4790, 840), box(-3130, 0, -2880, 260)]
NOMOOR = unary_union([LineString([(4768, -3228), (5010, -3505)]).buffer(26), box(4600, -3352, 4668, -3322), box(4795, -3790, 4900, -3560)])
BERTH = dict(x=4636.1, z=-3493.5, h=82.0)          # 本艇の係留位置(船体中心)と船首方位
_b = affinity.translate(affinity.rotate(box(-3.3, -13.5, 3.3, 14.8), BERTH["h"], origin=(0, 0)), BERTH["x"], BERTH["z"])
KEEP = [_b.buffer(0.9)]
# 出港路: ここには他船を置かない
OUT = LineString([(4632, -3493), (4700, -3502), (4760, -3487), (4830, -3470), (4890, -3478), (4930, -3510), (4985, -3570), (5080, -3600)]).buffer(24)
KEEP.append(OUT.difference(box(4600, -3520, 4664, -3440)))


def edges(poly, tol=1.0):
    for g in getattr(poly, "geoms", [poly]):
        if g.geom_type != "Polygon": continue
        for ring in [g.exterior, *g.interiors]:
            c = list(ring.simplify(tol).coords)
            yield from zip(c, c[1:])


for H in HARB:
    ps = [l.buffer(w / 2, cap_style=2) for l, w in pont if l.intersects(H)]
    ps += [Polygon(P(w["g"])).buffer(0) for w in osm["pier"] if len(w["g"]) > 3 and w["g"][0] == w["g"][-1] and Polygon(P(w["g"])).buffer(0).intersects(H)]
    ps.sort(key=lambda p: -p.length)
    for p in ps:
        for a, b in edges(p, 0.6):
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 9 and not LineString([a, b]).intersects(NOMOOR): try_edge(a, b, lmax=46)
    for a, b in edges(land.intersection(H), 1.5):
        on = lambda q: min(abs(q[0] - H.bounds[0]), abs(q[0] - H.bounds[2]), abs(q[1] - H.bounds[1]), abs(q[1] - H.bounds[3])) < 0.5
        if on(a) and on(b): continue
        if LineString([a, b]).centroid.intersects(NOMOOR): continue
        try_edge(a, b, lmax=84)
keep = [i for i, r in enumerate(placed) if not any(k.intersects(r) for k in KEEP)]
boats = [boats[i] for i in keep]; placed = [placed[i] for i in keep]
# 本艇の両隣は企画の見どころ(係留索の音、大型艇)なので必ず置く
def add(x, z, h, L, B=None, **k):
    B = B or beam_of(L)
    r = affinity.translate(affinity.rotate(box(-B / 2, -L / 2, B / 2, L / 2), h, origin=(0, 0)), x, z)
    global boats, placed
    kp = [i for i, q in enumerate(placed) if not q.buffer(0.3).intersects(r)]
    boats = [boats[i] for i in kp] + [dict(x=round(x, 1), z=round(z, 1), h=h, L=L, B=round(B, 2), **k)]; placed = [placed[i] for i in kp] + [r]
h = math.radians(BERTH["h"]); f = np.array([math.sin(h), -math.cos(h)]); r_ = np.array([math.cos(h), math.sin(h)])
stern = np.array([BERTH["x"], BERTH["z"]]) - f * 13.5
for side, L in ((+1, 34.0), (-1, 24.0)):
    B = beam_of(L); c = stern + f * (L / 2) + r_ * side * (3.3 + 1.7 + B / 2)
    add(float(c[0]), float(c[1]), BERTH["h"], L, B, neighbour=1)
# ヴィルフランシュ湾に錨泊する艇(航空写真の位置)と客船
for x, z, h, L in [(-4592, 812, 188, 52), (-4204, 962, 182, 60), (-4197, 1152, 175, 66), (-4725, 1168, 176, 48), (-4668, 1440, 172, 46), (-4684, 1802, 186, 40), (-4068, 1180, 205, 32), (-4095, 1396, 205, 36), (-4218, 810, 215, 20), (-4080, 838, 215, 24), (-4096, 716, 210, 26), (-4275, 322, 40, 22), (-4294, 212, 10, 15), (-3920, 808, 60, 20), (-3950, 694, 60, 18), (-3888, 690, 65, 14), (-4172, 460, 40, 18), (-4796, 1622, 320, 34)]:
    add(x, z, h, L, anchored=1)
CRUISE = dict(x=6050, z=-2700, h=205, L=292, B=36)      # モナコ沖に錨泊する客船(陸の眺めを塞がない沖側)
MOORBUOY = [(-4576, 0), (-4540, -10), (-4500, 6), (-4548, 46), (-4505, 58), (-4470, 30), (-4900, 1020), (-4872, 1062), (-4908, 1106), (-4880, 1150), (-4915, 1192), (-4886, 1240), (-4900, 1280), (-4862, 1190)]
for i, (x, z) in enumerate(MOORBUOY): add(x, z, 185 + (i * 37 % 20) - 10, 8 + (i * 5 % 5), buoy=1)
print("moored boats", len(boats), f"{time.time()-T0:.1f}s", "L>30:", sum(b["L"] > 30 for b in boats))
pickle.dump(placed, open(os.path.join(WORK, "boats_rect.pkl"), "wb"))

# ---- 距離場 ----
cr = affinity.translate(affinity.rotate(box(-CRUISE["B"] / 2, -CRUISE["L"] / 2, CRUISE["B"] / 2, CRUISE["L"] / 2), CRUISE["h"], origin=(0, 0)), CRUISE["x"], CRUISE["z"])
obst = unary_union([solid, cr] + placed).buffer(0)
import rasterio.features, rasterio.transform


def raster(geom, x0, z0, res, nx, nz):
    # 行=z(南向き), 列=x。セル中心で判定
    tr = rasterio.transform.Affine(res, 0, x0, 0, res, z0)
    return rasterio.features.rasterize([(geom, 1)], out_shape=(nz, nx), transform=tr, fill=0, dtype=np.uint8)


def sdf(geom, x0, z0, res, nx, nz):
    m = raster(geom, x0, z0, res, nx, nz).astype(bool)
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) * res


meta = dict(lat0=LAT0, lon0=LON0, mLat=M_LAT, mLon=M_LON, berth=BERTH, boats=boats, cruise=CRUISE, grids={})


def save_grid(name, a, x0, z0, res, scale, off):
    """16bit値を PNG の RG に入れる。値 = (R*256+G)*scale + off"""
    q = np.clip(np.round((a - off) / scale), 0, 65535).astype(np.uint16)
    im = np.zeros((*q.shape, 3), np.uint8); im[..., 0] = q >> 8; im[..., 1] = q & 255
    Image.fromarray(im).save(os.path.join(WOUT, f"nav_{name}.png"), optimize=True)
    meta["grids"][name] = dict(x0=x0, z0=z0, res=res, w=q.shape[1], h=q.shape[0], scale=scale, off=off)
    print(f"  {name} {q.shape} {os.path.getsize(os.path.join(WOUT, f'nav_{name}.png'))//1024}KB  {a.min():.1f}..{a.max():.1f}")


save_grid("herc", np.clip(sdf(obst, 4100, -3780, 2.0, 560, 560), -40, 400), 4100, -3780, 2.0, 0.01, -50)
ww, hh = int((X1 - X0 + 2000) // 10), int((Z1 - Z0 + 2000) // 10)
D = sdf(obst, X0 - 1000, Z0, 10.0, ww, hh)
save_grid("sea", np.clip(D, -100, 6000), X0 - 1000, Z0, 10.0, 0.1, -100)

# ---- 水深: EMODnetと離岸距離から近岸の勾配を補う ----
import rasterio
with rasterio.open(os.path.join(RAW, "emodnet.tif")) as f:
    E_ = f.read(1).astype(float); tr = f.transform
gx = X0 - 1000 + (np.arange(int((X1 - X0 + 2000) // 40)) + .5) * 40; gz = Z0 + (np.arange(int((Z1 - Z0 + 2000) // 40)) + .5) * 40
GX, GZ = np.meshgrid(gx, gz); LON, LAT = xz2ll(GX, GZ)
c, r = ~tr * (LON, LAT)
E_[~np.isfinite(E_)] = 0
dep = -ndi.map_coordinates(E_, [r - .5, c - .5], order=1, mode="nearest")
dl = sdf(solid, X0 - 1000, Z0, 40.0, len(gx), len(gz))
near = 0.8 + np.maximum(dl, 0) * 0.085                      # 近岸: 100mで約9m
w = np.clip((dl - 90) / 260, 0, 1)
depth = np.where(dep > 1, near * (1 - w) + np.maximum(dep, near * .5) * w, np.minimum(near, 30))
depth[dl < -20] = 0
harb = np.zeros_like(depth, bool)
for H in HARB[:1]: harb |= contains_xy(H, GX, GZ)
depth = np.where(harb & (dl > 0), np.maximum(depth, 8 + 10 * np.clip((GX - 4200) / 700, 0, 1)), depth)
_i = ndi.distance_transform_edt(depth <= 0.01, return_distances=False, return_indices=True)
depth = np.where((depth <= 0.01) & (dl > -160), depth[tuple(_i)], depth)      # 岸のセルは隣の水深で埋める
save_grid("depth", np.clip(depth, 0, 1200), float(X0 - 1000), float(Z0), 40.0, 0.05, 0)

# ---- 波の遮蔽: 南〜南西から来る波がどれだけ届くか ----
res = 40.0; m = raster(solid, X0 - 1000, Z0, res, len(gx), len(gz)).astype(bool)
acc = np.zeros(m.shape); wsum = 0
for a in range(80, 285, 6):
    wt = max(0, math.cos(math.radians(a - 185))) ** 2 + 0.02
    dx, dz = math.sin(math.radians(a)), -math.cos(math.radians(a))
    vis = np.ones(m.shape)
    for k in range(1, 90):
        sh = ndi.shift(m, (-dz * k * 40 / res, -dx * k * 40 / res), order=0, cval=0)
        vis[sh] = np.minimum(vis[sh], 0)
    acc += wt * vis; wsum += wt
ex = ndi.gaussian_filter(np.where(m, 0, acc / wsum), 1.2) / np.maximum(ndi.gaussian_filter((~m).astype(float), 1.2), .05)
ex = 0.10 + 0.90 * np.clip(ex, 0, 1) ** 0.8
for H, lo in ((HARB[0], .10), (HARB[1], .08), (HARB[4], .1)):
    ins = contains_xy(H.buffer(-30), GX, GZ); ex = np.where(ins & (GX < 4880), np.minimum(ex, lo), ex)
ex = ndi.gaussian_filter(ex, 1.0)
save_grid("shelter", ex, float(X0 - 1000), float(Z0), res, 1 / 4096, 0)
json.dump(meta, open(os.path.join(WORK, "nav.json"), "w"))
json.dump(meta, open(os.path.join(WOUT, "nav.json"), "w"), separators=(",", ":"))
print(f"done {time.time()-T0:.1f}s")
for n, (x, z) in dict(berth=(4632, -3493), exit=(4925, -3510), open=(2000, 1500), bay=(-4480, 650), cape=(-3000, 3900)).items():
    i, j = int((x - gx[0]) / 40), int((z - gz[0]) / 40); print(n, "depth %.1f shelter %.2f" % (depth[j, i], ex[j, i]))
