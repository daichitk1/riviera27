"""樹木の絵(色・透過・法線)を、枝と葉を組み立てた立体から描き出す。1枚に4×4種。
並び: 0,1 アレッポマツ / 2,3 同(別形) / 4,5 カサマツ / 6,7 イトスギ / 8,9 広葉樹 / 10,11 オリーブと低木 / 12,13 ヤシ / 14,15 予備"""
import os, sys, math, time
import numpy as np, bpy
from PIL import Image
from geo_common import ASSETS
T0 = time.time(); OUT = os.path.join(ASSETS, "trees"); os.makedirs(OUT, exist_ok=True); S = 256; rng = np.random.default_rng(5)
AS = [.86, .92, 1.25, .30, .98, 1.15, .62]
class G:
    def __init__(s): s.V, s.F, s.N, s.M, s.C = [], [], [], [], []; s.n = 0
    def add(s, V, F, N, m, C): s.V.append(V); s.F.append(F + s.n); s.N.append(N); s.M.append(np.full(len(F), m)); s.C.append(C); s.n += len(V)
    def tube(s, P, R, k=7, c=(.23, .17, .13)):
        P = np.array(P, float); R = np.broadcast_to(R, len(P)); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; a = np.cross(t, [0.3, .1, 1.]); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(t, a); th = np.arange(k) / k * 2 * np.pi; N = (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]); V = P[:, None] + N * R[:, None, None]; i = np.arange(len(P) - 1)[:, None] * k; j = np.arange(k)[None]; j2 = (j + 1) % k; F = np.stack([i + j, i + j2, i + k + j2, i + j, i + k + j2, i + k + j], -1).reshape(-1, 3); s.add(V.reshape(-1, 3), F, N.reshape(-1, 3), 0, np.tile(np.array(c) * rng.uniform(.85, 1.15), (len(P) * k, 1)))
    def leaves(s, C, R, n, size, col, ctr=None, flat=1., var=.25, up=.0):
        """球状に散らした葉。法線は房の外向きに寄せ、柔らかな陰影にする"""
        d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); r = rng.random(n) ** .45; o = d * r[:, None] * np.array([1, 1, flat]) * R; p = C + o; q = rng.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); u = np.cross(q, d + 1e-3); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(q, u); sz = size * rng.uniform(.6, 1.3, n)[:, None]; V = np.stack([p - u * sz * .5, p + u * sz * .5, p + w * sz], 1).reshape(-1, 3); c0 = C if ctr is None else ctr; N = (p - c0); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; N = N * .75 + d * .5 + np.array([0, 0, .25 + up]); N /= np.linalg.norm(N, axis=1, keepdims=True); k = rng.uniform(1 - var, 1 + var, n)[:, None] * (.62 + .45 * r[:, None]); s.add(V, np.arange(n * 3).reshape(-1, 3), np.repeat(N, 3, 0), 1, np.repeat(np.array(col) * k, 3, 0))
def limb(p0, p1, r0, r1, wob=.05, n=6):
    t = np.linspace(0, 1, n)[:, None]; L = np.linalg.norm(np.subtract(p1, p0)); P = np.array(p0) * (1 - t) + np.array(p1) * t; P[1:-1] += rng.normal(size=(n - 2, 3)) * wob * L; return P, np.linspace(r0, r1, n)
def pine(asp, open_):
    g = G(); lean = rng.uniform(-.06, .06); top = np.array([lean, 0, .93]); P, R = limb((0, 0, 0), top, .022, .006, .014, 9); g.tube(P, R, c=(.26, .20, .16)); ctr = np.array([lean * .6, 0, .52])
    for k in range(36 if open_ else 46):
        t = rng.uniform(.20, .99); b = np.array([np.interp(t * .93, P[:, 2], P[:, i]) for i in range(3)]); a = rng.uniform(0, 2 * np.pi); L = asp * .46 * (math.sin(min(1, (1.06 - t) / .55) * 1.57)) ** .8 * rng.uniform(.55, 1.05) * (1 if t > .36 else .78); e = b + np.array([math.cos(a) * L, math.sin(a) * L, L * rng.uniform(.12, .42)]); Q, r = limb(b, e, .007, .002, .05); g.tube(Q, r, 5, (.24, .19, .15))
        for m in range(3): c = b + (e - b) * rng.uniform(.55, 1.05) + rng.normal(size=3) * .02; g.leaves(c, rng.uniform(.05, .085), 420, .020, (.092, .128, .052), ctr, .62)
    g.leaves(top + [0, 0, -.02], .07, 500, .020, (.10, .14, .055), ctr, .7); return g
def umbrella():
    g = G(); f = .52; P, R = limb((0, 0, 0), (rng.uniform(-.05, .05), 0, f), .026, .016, .010, 8); g.tube(P, R, c=(.30, .21, .16)); ctr = np.array([0, 0, .50]); top = P[-1]
    for k in range(44):
        a = k * 2.399 + rng.uniform(-.2, .2); r = .58 * math.sqrt((k + .5) / 44); e = np.array([math.cos(a) * r, math.sin(a) * r, .885 - .34 * (r / .6) ** 2.2 + rng.uniform(-.02, .02)]); Q, q = limb(top + [0, 0, rng.uniform(-.06, .02)], e, .009, .002, .03); g.tube(Q, q, 5, (.28, .20, .15)); g.leaves(e, .085, 900, .019, (.078, .122, .045), ctr, .55, up=.25)
    return g
def cypress():
    g = G(); g.tube(*limb((0, 0, 0), (0, 0, .9), .014, .004, .0, 5))
    for k in range(80):
        z = rng.uniform(.05, .97); r = .125 * min(1, (z / .16)) ** .5 * (1 - max(0, (z - .30) / .70) ** 1.7) + .008; a = rng.uniform(0, 6.283); c = np.array([math.cos(a) * r * .55, math.sin(a) * r * .55, z]); g.leaves(c, max(.022, r * .62), 420, .015, (.050, .078, .036), np.array([0, 0, z - .04]), 1.7, .2)
    return g
def broad(asp, col, trunk=.20, low=False):
    g = G(); P, R = limb((0, 0, 0), (0, 0, .42), .022, .012, .015, 6); g.tube(P, R, c=(.27, .22, .17)); ctr = np.array([0, 0, .5])
    for k in range(64):
        d = rng.normal(size=3); d /= np.linalg.norm(d); d[2] = abs(d[2]) * 1.0 - .25; r = rng.uniform(.55, 1); c = np.array([d[0] * asp * .40 * r, d[1] * asp * .40 * r, (.10 if low else .20) + .30 + d[2] * .42 * r]); g.tube(*limb(P[3], c, .006, .002, .05), 4); g.leaves(c, .10, 520, .024, col, ctr, .85)
    return g
def palm():
    g = G(); P, R = limb((0, 0, 0), (rng.uniform(-.03, .03), 0, .74), .022, .016, .008, 10); g.tube(P, R, 9, (.30, .24, .18)); top = P[-1]
    for k in range(46):
        a = k * 2.399; e = rng.uniform(-.55, 1.15); L = rng.uniform(.28, .36); d = np.array([math.cos(a), math.sin(a), 0]); t = np.linspace(0, 1, 12)[:, None]; Q = top + d * (t * L * math.cos(e * .8)) + np.array([0, 0, 1]) * (t * L * math.sin(e) - t ** 2 * L * .55); g.tube(Q, np.linspace(.0035, .001, 12), 4, (.20, .22, .09)); side = np.cross(d, [0, 0, 1])
        for i in range(1, 12):
            for sgn in (-1, 1):
                for m in range(3): b = Q[i] - (Q[i] - Q[i - 1]) * m / 3; w = .085 * math.sin(min(1, i / 11 + .12) * 2.9) + .012; tip = b + side * sgn * w + d * w * .5 + np.array([0, 0, -w * .45]); V = np.array([b - d * .003, b + d * .003, tip]); N = np.array([0, 0, 1.]) + d * .25 + side * sgn * .2; N /= np.linalg.norm(N); g.add(V, np.array([[0, 1, 2]]), np.tile(N, (3, 1)), 1, np.tile(np.array([.085, .125, .042]) * rng.uniform(.7, 1.25), (3, 1)))
    return g
gen = [lambda: pine(.86, 1), lambda: pine(.86, 0), lambda: pine(.92, 0), lambda: pine(.92, 1), umbrella, umbrella, cypress, cypress, lambda: broad(.98, (.088, .125, .045)), lambda: broad(.98, (.105, .130, .050)), lambda: broad(1.15, (.135, .150, .095), .02, True), lambda: broad(1.15, (.095, .125, .055), .02, True), palm, palm]; aw = [AS[0], AS[0], AS[1], AS[1], AS[2], AS[2], AS[3], AS[3], AS[4], AS[4], AS[5], AS[5], AS[6], AS[6]]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = S; sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "32"; sc.cycles.filter_width = 1.1
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.location = (0, -5, .5); cam.rotation_euler = (math.pi / 2, 0, 0)
def mat(kind):
    m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial")
    if kind == "n": g = nt.nodes.new("ShaderNodeNewGeometry"); v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (.5, -.5, .5); v.inputs[2].default_value = (.5, .5, .5); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1; mr.inputs[4].default_value = -1; nt.links.new(g.outputs["Backfacing"], mr.inputs[0]); fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "SCALE"; nt.links.new(g.outputs["Normal"], fl.inputs[0]); nt.links.new(mr.outputs[0], fl.inputs["Scale"]); nt.links.new(fl.outputs[0], v.inputs[0]); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(v.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    else: a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "col"; b = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(a.outputs["Color"], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0])
    return m
Mc, Mn = mat("c"), mat("n"); A = np.zeros((S * 4, S * 4, 4)); B = np.zeros((S * 4, S * 4, 3)); tmp = os.path.join(os.environ.get("SCR", "/tmp"), "tree.exr")
for k, f in enumerate(gen):
    g = f(); V, F, N, C = np.concatenate(g.V), np.concatenate(g.F), np.concatenate(g.N), np.concatenate(g.C); V[:, 0] /= aw[k] / 1.0; V[:, 2] /= 1.06; me = bpy.data.meshes.new("t"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32)); at = me.attributes.new("col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel()); me.update(); me.validate(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); ob = bpy.data.objects.new("t", me); sc.collection.objects.link(ob); cam.data.ortho_scale = 1.0; cam.location = (0, -5, .5); res = []
    for m, spp in ((Mc, 24), (Mn, 24)):
        me.materials.clear(); me.materials.append(m); sc.cycles.samples = spp; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp); a = np.empty(S * S * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); res.append(a.reshape(S, S, 4)[::-1])
    r, c = k // 4, k % 4; a = res[0]; al = a[..., 3:4]; col = np.where(al > .02, a[..., :3] / np.maximum(al, .02), 0); n = res[1][..., :3] / np.maximum(res[1][..., 3:4], .02); A[r * S:(r + 1) * S, c * S:(c + 1) * S] = np.concatenate([col, al], -1); B[r * S:(r + 1) * S, c * S:(c + 1) * S] = n; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); print(k, len(F), f"{time.time()-T0:.1f}s", flush=True)
from scipy import ndimage as ndi
ok = A[..., 3] > .05; j, i = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); col = A[j, i, :3]; nn = np.clip(B[j, i], 0, 1); srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
Image.fromarray(np.round(np.concatenate([srgb(np.clip(col, 0, 1)), A[..., 3:4]], -1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "atlas_c.png"), optimize=True); Image.fromarray(np.round(nn * 255).astype(np.uint8)).save(os.path.join(OUT, "atlas_n.jpg"), quality=90, subsampling=0); print("完了", f"{time.time()-T0:.1f}s", os.path.getsize(os.path.join(OUT, "atlas_c.png")))
