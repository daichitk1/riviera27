"""PARTS を Blender に読み込む共通部分(試し描きと焼き込みで使う)。Blender座標 = (x, -z, y)"""
import pickle, os
import numpy as np, bpy
from geo_common import WORK
B = lambda V: np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
ALB = {"gel": (.86, .86, .84), "hullp": (.86, .86, .84), "xglass": (.012, .013, .016), "blk": (.02, .02, .022), "teak": (.44, .29, .17), "steel": (.62, .62, .62), "fabric": (.74, .70, .62), "outf": (.76, .73, .66), "leather": (.76, .70, .61), "walnut": (.20, .105, .055), "oak": (.40, .27, .165), "carpet": (.60, .56, .49), "panel": (.80, .78, .73), "ceil": (.82, .80, .76), "suede": (.10, .095, .09), "marble": (.80, .79, .77), "dark": (.035, .035, .04), "lacq": (.70, .67, .61), "screen": (.02, .03, .05), "linen": (.86, .85, .81), "navyf": (.055, .08, .14), "throw": (.16, .22, .30), "sheer": (.84, .82, .77), "bronze": (.40, .28, .16), "canvas": (.80, .75, .64), "rug": (.62, .57, .49), "stitch": (.80, .74, .62), "seam": (.35, .33, .30), "leaf": (.16, .22, .10), "solid": (1, 1, 1), "art": (.45, .5, .5), "mirror": (.8, .8, .8), "chart": (.75, .8, .8), "name": (.86, .86, .84), "glass": (.9, .95, .95), "tint": (.2, .22, .24), "navR": (.5, .02, .02), "navG": (.02, .4, .1), "navW": (.8, .8, .75), "lampS": (.9, .85, .75), "lampH": (.7, .15, .05), "lampL": (.9, .85, .75), "lampD": (.9, .85, .75)}
for _k in "SHLD": ALB["lamp" + _k + "x"] = ALB["lamp" + _k + "s"] = ALB["lamp" + _k]


def load(skip=("glass", "tint"), merge=None):
    P = pickle.load(open(os.path.join(WORK, "yacht_parts.pkl"), "rb")); out = {}
    for g, m, V, N, UV, F, lm, c in P:
        if m in skip: continue
        out.setdefault((g, m), []).append((V, N, UV, F, lm, c))
    return out


def mesh(name, V, F, mat=None, N=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", B(V).astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 3).astype(np.int32)); me.update(calc_edges=True)
    if N is not None: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); q = np.linalg.norm(N, axis=1, keepdims=True); N = np.where(q > 1e-6, N / np.maximum(q, 1e-6), [0, 1, 0]); me.normals_split_custom_set_from_vertices(B(N).astype(np.float32).tolist())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob


def material(name, col, rough=.5, metal=0, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.view_settings.view_transform = "AgX"; return s
