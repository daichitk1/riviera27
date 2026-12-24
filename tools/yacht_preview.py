"""形の確認用の試し描き。使い方: yacht_preview.py 出力先 視点名..."""
import sys, math, os
import numpy as np, bpy
from mathutils import Vector
from yacht_blender import *
OUT, names = sys.argv[1], sys.argv[2:]; S = reset(); S.cycles.samples = int(os.environ.get('SPP', 24)); S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.render.resolution_x, S.render.resolution_y = [int(v) for v in os.environ.get('RES', '960x540').split('x')]
ROUGH = {"gel": .15, "steel": .12, "walnut": .22, "marble": .12, "xglass": .05, "leather": .42, "lacq": .25, "bronze": .3, "mirror": .02, "screen": .1, "dark": .5}; METAL = {"steel", "bronze", "mirror"}
for (g, m), L in load().items():
    V, N, F, n0 = [], [], [], 0
    for v, n, uv, f, lm, c in L: V.append(v); N.append(n); F.append(f + n0); n0 += len(v)
    mesh(g + "_" + m, np.concatenate(V), np.concatenate(F), material(g + m, ALB[m], ROUGH.get(m, .75), 1 if m in METAL else 0, 6 if m.startswith("lamp") else 0), np.concatenate(N))
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB"); mp = nt.nodes.new("ShaderNodeMath"); mp.operation = "MULTIPLY_ADD"; mp.inputs[1].default_value = .5; mp.inputs[2].default_value = .5
nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], mp.inputs[0]); nt.links.new(mp.outputs[0], cr.inputs[0]); e = cr.color_ramp.elements; e[0].position = .45; e[0].color = (.03, .07, .10, 1); e[1].position = .5; e[1].color = (.75, .72, .68, 1); q = e.new(.8); q.color = (.22, .38, .70, 1); nt.links.new(cr.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 1.1
l = bpy.data.lights.new("sun", "SUN"); l.energy = 4; l.angle = .01; l.color = (1, .86, .68); o = bpy.data.objects.new("sun", l); S.collection.objects.link(o); o.rotation_euler = (math.radians(58), 0, math.radians(40))
VIEWS = {  # 目の位置(船体座標), 注視点, 画角
    "stbdaft": ((17, 6, 19), (0, 2.2, 1), 42), "portbow": ((-15, 5, -20), (0, 2, -1), 42), "side": ((30, 3.5, 0), (0, 2.6, 0), 46), "saloon": ((.2, 3.15, 7.6), (-.6, 2.6, 0), 78), "saloon2": ((-.4, 3.15, 1.2), (-.6, 2.5, 8), 78), "galley": ((1.2, 3.15, 3.0), (-2.2, 2.6, .6), 74), "helm": ((-.2, 3.45, -1.2), (.7, 2.75, -4.6), 74), "helmseat": ((.95, 3.18, -2.98), (.95, 2.85, -7), 70), "master": ((.1, .9, .2), (-.2, 0, 5), 84), "bedview": ((.48, .28, 4.45), (.6, .25, 0), 84), "hall": ((-.1, .9, -.5), (-.6, .3, -4), 84), "stairs": ((-2.18, 3.15, .4), (-2.18, .4, -3), 78), "terrace": ((-1.6, 3.15, 8.6), (.8, 2.2, 12.5), 78), "upper": ((-.2, 5.45, 8.6), (0, 4.7, 0), 78), "upperaft": ((.2, 5.45, 2.2), (.2, 4.6, 12), 78), "bow": ((1.9, 3.5, -7.4), (-.4, 2.4, -12.5), 78), "foredeck": ((0, 3.3, -11.5), (0, 2.8, -4), 78), "sofa": ((.9, 2.6, 6.6), (-2.2, 2.15, 5.4), 50), "coffee": ((.1, 2.6, 6.3), (-.85, 1.95, 5.4), 40), "sidedeck": ((2.6, 3.15, 9.0), (2.6, 2.6, 0), 70)}
for n in names or VIEWS:
    p, t, f = VIEWS[n]; c = bpy.data.cameras.new(n); c.lens_unit = "FOV"; c.angle = math.radians(f); c.clip_start = .02; ob = bpy.data.objects.new(n, c); S.collection.objects.link(ob); a = Vector((p[0], -p[2], p[1])); b = Vector((t[0], -t[2], t[1])); ob.location = a; ob.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler(); S.camera = ob; inside = p[1] < 3.6 and abs(p[0]) < 2.2 and p[2] < 7.9 and p[2] > -5; S.view_settings.exposure = 2.0 if inside else -.4; S.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
