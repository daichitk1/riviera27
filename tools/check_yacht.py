"""艇の形の点検。data/work/yacht_mesh.npz(見た目)と walk.json(check_yacht.mjs が集めた歩ける地点)を比べる。
 1 床: 見た目の床と歩く高さの差  2 体: 家具や壁を通り抜けないか  3 目: 目の前の面までの距離
 4 裏面: 歩ける場所と座席から、面の裏側が見えないか  5 穴: 船内から出した光線が、窓を通らずに外へ抜けないか"""
import json, os, sys, collections
import numpy as np, bpy      # bpy を先に読むと mathutils が使える
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/work"); N = int(sys.argv[1]) if len(sys.argv) > 1 else 300; bad = 0
D = {k: x for k, x in np.load(os.path.join(W, "yacht_mesh.npz")).items()}; V = D["v"].astype(float); F = D["f"].astype(int); gn, mn = [str(x) for x in D["groups"]], [str(x) for x in D["mats"]]; g = np.zeros(len(F), int); m = np.zeros(len(F), int)
for a, b, i, n in D["r"][:, :4]: g[i:i + n] = a; m[i:i + n] = b
P = V[F]; nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-12)[:, None]; vs = [tuple(x) for x in V]; tree = lambda k: (k, BVHTree.FromPolygons(vs, [tuple(int(y) for y in F[i]) for i in k], all_triangles=True))
def rep(name, ok, info=""):
    global bad; bad += not ok; print("合格  " if ok else "不合格", name, "…", info)
J = json.load(open(os.path.join(W, "walk.json"))); walk = J["walk"]; door = np.array([q.startswith("d_") for q in gn]); GL = {i for i, q in enumerate(mn) if q in ("glass", "tint", "navR", "navG", "navW")}; THIN = {i for i, q in enumerate(mn) if q in ("sheer", "leaf", "throw", "stitch", "canvas") or q.startswith("lamp")}
rg = np.random.default_rng(1); RAMP = {"stairUp", "stairDown", "helmstep"}      # 階段は、歩く高さが斜面で踏み板は別(ずれて当然)
# 1〜3
k, b = tree(np.nonzero(~door[g])[0]); worst = (0, None); hit = collections.Counter(); eye = (9, None)
for x, y, z, f in walk:
    if f not in RAMP:
        q, _, i, t = b.ray_cast(Vector((x + .003, y + .45, z + .002)), Vector((0, -1, 0)), 1.2); e = abs(q[1] - y) if i is not None else 9
        if e > worst[0]: worst = (e, (f, round(x, 2), round(z, 2)))
    for h in np.arange(.35, 1.52, .13):      # ひざから肩まで。頭のまわりは下の「目」で見る
        q, _, i, t = b.find_nearest(Vector((x, y + h, z)))
        if t < .06: hit[(f, gn[g[k[i]]], mn[m[k[i]]])] += 1
    q, _, i, t = b.find_nearest(Vector((x, y + 1.6, z)))
    if t < eye[0]: eye = (t, (f, round(x, 2), round(z, 2), mn[m[k[i]]]))
rep("床の高さが見た目と合う(3cm以内)", worst[0] < .03, f"最大 {worst[0] * 100:.1f}cm {worst[1]}、{len(walk)}地点"); rep("体が家具や壁を通り抜けない", not hit, str(hit.most_common(5)) if hit else ""); rep("目の前の面が近すぎない(6cm以上)", eye[0] > .06, f"最短 {eye[0] * 100:.1f}cm {eye[1]}")
# 4
k, b = tree(np.nonzero(~np.isin(m, list(GL)))[0]); pts = [(x, y + 1.6, z) for x, y, z, _ in walk[::max(1, len(walk) // 500)]] + [tuple(s[:3]) for s in J["seats"]]; tot = back = 0; where = collections.Counter()
for p in pts:
    d = rg.normal(size=(N, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    for u in d:
        q, _, i, t = b.ray_cast(Vector(p), Vector(u)); tot += 1
        if i is None or t < .05 or m[k[i]] in THIN or nr[k[i]] @ u <= 0: continue
        back += 1; where[(gn[g[k[i]]], mn[m[k[i]]], *(round(c) for c in q))] += 1
rep("面の裏側が見えない(1万本に2本以下)", back <= tot * 2e-4, f"{tot}本中 {back}本 {where.most_common(3) if back else ''}")
# 5
k, b = tree(np.arange(len(F))); out = 0; tot = 0
def outside(x, y, z): return (z < -4.4 or z > 8.2 or abs(x) > 3.2 or y < -1.6) if y < 1.45 else (z < -5.7 or z > 8.35 or x > 2.35 or x < -2.95 or y > 3.78)
IN = [(a, h, c) for h in (2.1, 3.1) for a in (-1.8, 0, 1.4) for c in (-3.1, -2.2, -.6, 1, 3, 5, 7.2)] + [(a, h, c) for h in (.9, -.1) for a in (-1.9, 0, 1.5) for c in (.6, 2.2, 3.6)] + [(a, .9, c) for a in (-.8, 0, .8) for c in (-3, -2, -.7)]
for p in IN:
    d = rg.normal(size=(N * 10, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    for u in d: q, _, i, t = b.ray_cast(Vector(p), Vector(u)); tot += 1; out += i is None or outside(*q)
rep("船内の壁に穴がない(1万本に1本以下)", out <= tot * 1e-4, f"{tot}本中 {out}本")
sys.exit(1 if bad else 0)
