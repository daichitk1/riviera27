"""照明の焼き込み。1回の計算でRGBに別々の光源を割り当てる(材質は無彩色にして混ざらないようにする)。
使い方: bake_yacht.py a|b|c|g|col|v|o サンプル数
 a: 右舷の空/左舷の空/船首の空  b: 船尾の空/ラウンジ照明/寝室照明  c: 操縦席の夜間灯/屋外照明/計器画面  g: 位置と法線(ノイズ除去用)  col: 色の回り込み
 v: まわりに見える面のうち裏面の割合(他の部品に埋まって見えない所を見分ける)
 o: 4cm以内に物がない向きの割合(家具の裏や下など、ふさがれて見えない所を見分ける)"""
import sys, os, time, math
import numpy as np, bpy
from yacht_blender import *
W_, SPP = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 64; T0 = time.time(); S = reset(); D = {k: v for k, v in np.load(os.path.join(WORK, "yacht_mesh.npz")).items()}; gn, mn = list(D["groups"]), list(D["mats"]); R = D["r"]; RES = int(os.environ.get("RES", 2450))
S.cycles.samples = SPP; S.cycles.use_denoising = False; S.cycles.max_bounces = 7; S.cycles.diffuse_bounces = 6; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False; S.cycles.sample_clamp_indirect = 12; S.cycles.use_adaptive_sampling = False; S.render.threads_mode = "FIXED"
if W_ == "v": S.cycles.max_bounces = S.cycles.diffuse_bounces = 1
S.render.threads = int(os.environ.get("TH", 4))
img = bpy.data.images.new("bake", RES, RES, alpha=False, float_buffer=True); lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]
def emi(m):       # 光源の強さ (R,G,B)
    if not m.startswith("lamp"): return (0, 0, .9) if (m == "screen" and W_ == "c") else None
    k = m[4]; e = 330 if m.endswith("x") else 3.2 if m.endswith("s") else {"S": 26, "L": 22, "H": 14, "D": 60}[k]
    if W_ == "b": return (0, e, 0) if k == "S" else (0, 0, e) if k == "L" else (0, 0, 0)
    if W_ == "c": return (e, 0, 0) if k == "H" else (0, e, 0) if k == "D" else (0, 0, 0)
    if W_ == "col": return (e * .02,) * 3 if k in "SL" else (0, 0, 0)
    return (0, 0, 0)
THIN = ("sheer", "leaf", "throw")      # 1枚の布や葉。裏から見えていてもおかしくない
def matof(m):
    c = ALB[m]; c = c if W_ == "col" else (min(.82, lum(c)),) * 3; e = emi(m); mt = bpy.data.materials.new(m); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfDiffuse"); b.inputs[0].default_value = (*c, 1)
    if W_ == "v":
        ge = nt.nodes.new("ShaderNodeNewGeometry"); em = nt.nodes.new("ShaderNodeEmission"); ad = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(b.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0]); mt.cycles.emission_sampling = "NONE"
        if m in THIN or m.startswith("lamp"): em.inputs[1].default_value = 0
        else: nt.links.new(ge.outputs["Backfacing"], em.inputs[1])
    elif W_ == "o": ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = .04; em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(ao.outputs["AO"], em.inputs[1]); nt.links.new(em.outputs[0], out.inputs[0]); mt.cycles.emission_sampling = "NONE"
    elif e is None: nt.links.new(b.outputs[0], out.inputs[0])
    else: em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*[q / max(1e-6, max(e)) for q in e], 1); em.inputs[1].default_value = max(e); nt.links.new(em.outputs[0], out.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t; t.select = True; return mt
SK = lambda m: m in ("glass", "tint", "navR", "navG", "navW"); LP = lambda m: m.startswith("lamp"); obs = []
for lampy in (0, 1):
    sel = [r for r in R if not SK(mn[r[1]]) and LP(mn[r[1]]) == bool(lampy)]; F = np.concatenate([D["f"][r[2]:r[2] + r[3]] for r in sel]); mi = np.concatenate([np.full(r[3], r[1]) for r in sel]); u, inv = np.unique(F, return_inverse=True); F2 = inv.reshape(-1, 3); ob = mesh("y%d" % lampy, D["v"][u], F2, None, D["n"][u]); me = ob.data; ul = me.uv_layers.new(name="lm"); ul.data.foreach_set("uv", D["u1"][u][F2.ravel()].astype(np.float32).ravel()); um = np.unique(mi); re = np.zeros(len(mn), int); re[um] = np.arange(len(um)); [me.materials.append(matof(mn[k])) for k in um]; me.polygons.foreach_set("material_index", re[mi].astype(np.int32)); me.update(); obs.append(ob)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; h, wd = 256, 512; phi = np.pi - 2 * np.pi * (np.arange(wd) + .5) / wd; el = np.pi * ((np.arange(h) + .5) / h - .5); X, Yy_ = np.cos(phi)[None] * np.ones((h, 1)), np.sin(phi)[None] * np.ones((h, 1)); E = np.where(el[:, None] >= 0, 1.0, .07 + .55 * np.exp(6 * np.sin(el[:, None])))
q = {"stbd": np.maximum(0, X) ** 2 * E, "port": np.maximum(0, -X) ** 2 * E, "bow": np.maximum(0, Yy_) ** 2 * E, "stern": np.maximum(0, -Yy_) ** 2 * E}; Z = np.zeros((h, wd)); ch = {"a": (q["stbd"], q["port"], q["bow"]), "b": (q["stern"], Z, Z), "c": (Z, Z, Z), "col": (E * np.ones((h, wd)),) * 3, "g": (Z, Z, Z), "v": (Z, Z, Z), "o": (Z, Z, Z)}[W_]
en = bpy.data.images.new("env", wd, h, alpha=False, float_buffer=True); en.colorspace_settings.name = "Non-Color"; en.pixels.foreach_set(np.stack([*ch, np.ones((h, wd))], -1).astype(np.float32).ravel()); tx = nt.nodes.new("ShaderNodeTexEnvironment"); tx.image = en; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], tx.inputs[0]); nt.links.new(tx.outputs[0], nt.nodes["Background"].inputs[0])
img.colorspace_settings.name = "Non-Color"; bpy.context.view_layer.objects.active = obs[0]; obs[0].select_set(True); obs[1].select_set(False); print("準備", f"{time.time()-T0:.1f}s", flush=True)
def get(): a = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(RES, RES, 4)[..., :3].copy()
if W_ == "g":
    for t in ("POSITION", "NORMAL"):
        kw = dict(normal_space="OBJECT") if t == "NORMAL" else {}; bpy.ops.object.bake(type=t, margin=0, use_clear=True, **kw); np.save(os.path.join(WORK, f"bake_{t.lower()}.npy"), get())
else: bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True) if W_ == "o" else bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT"} if W_ == "v" else {"DIRECT", "INDIRECT"}, margin=0, use_clear=True); a = get(); np.save(os.path.join(WORK, f"bake_{W_}.npy"), a); print("範囲", np.percentile(a[a.max(-1) > 0], [5, 50, 95, 99.9], axis=0).round(3).tolist())
print(W_, SPP, "spp", f"{time.time()-T0:.1f}s", flush=True)
