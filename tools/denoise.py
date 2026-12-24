"""焼き込みのノイズを取る。使い方: denoise.py a b c col  出力: data/work/den_*.npy
1. 展開図の上で、Open Image Denoise(Blender に入っているもの)にかける
2. 小さな島に残るむらと島どうしの差を、船内の空間で近い点どうし(同じ面、同じ向き)をならして消す"""
import os, sys, time
import numpy as np, bpy
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from geo_common import WORK
import lightmask as LM
T0 = time.time(); D = {k: v for k, v in np.load(os.path.join(WORK, "yacht_mesh.npz")).items()}; pos, nrm, va = LM.load(D)
def spread(ok, g=8, W=4096):
    """展開図の島は2点しか離れていないので、そのまま処理すると隣の島の明るさが縁に混ざる。島ごとに切り離し、まわりを g 点あけて並べ直す"""
    lab, n = ndi.label(ok); sl = ndi.find_objects(lab); y0, x0 = np.array([s[0].start for s in sl]), np.array([s[1].start for s in sl]); h, w = np.array([s[0].stop for s in sl]) - y0 + 2 * g, np.array([s[1].stop for s in sl]) - x0 + 2 * g; oy, ox = np.zeros(n, int), np.zeros(n, int); x = y = top = 0
    for k in np.lexsort((-w, -h)):
        if x + w[k] > W: x, y, top = 0, y + top, 0
        oy[k], ox[k] = y, x; x += w[k]; top = max(top, h[k])
    j, i = np.nonzero(ok); l = lab[j, i] - 1; print("島", n, "並べ直した大きさ", W, y + top); return (j, i), (j - y0[l] + oy[l] + g, i - x0[l] + ox[l] + g), y + top, W
src, dst, H, W = spread(np.abs(pos).sum(-1) > 0); see = np.zeros((H, W), bool); see[dst] = va[src]
def put(a):
    o = np.zeros((H, W) + a.shape[2:], np.float32); o[dst] = a[src]; return o
def pull_push(a, m):
    """見えない点を、まわりの見える点を段階的に粗く平均した値で埋める。いちばん近い点を伸ばすと筋になり、模様として残ってしまう"""
    lev, x, w = [], a * m[..., None], m[..., None].astype(np.float32)
    while max(x.shape[:2]) > 4:
        lev.append((x, w)); p = [(0, s % 2) for s in x.shape[:2]] + [(0, 0)]; x, w = np.pad(x, p), np.pad(w, p); q = lambda t: t[::2, ::2] + t[1::2, ::2] + t[::2, 1::2] + t[1::2, 1::2]; x, w = q(x), q(w); s = np.maximum(w, 1); x, w = x / s, w / s
    y = x / np.maximum(w, 1e-6)
    for x, w in reversed(lev):
        h, k = x.shape[:2]; r = [np.clip((np.arange(n) + .5) / 2 - .5, 0, y.shape[i] - 1) for i, n in enumerate((h, k))]; a0, a1 = r[0].astype(int), r[1].astype(int); b0, b1 = np.minimum(a0 + 1, y.shape[0] - 1), np.minimum(a1 + 1, y.shape[1] - 1); f, g = (r[0] - a0)[:, None, None].astype(np.float32), (r[1] - a1)[None, :, None].astype(np.float32)
        up = (y[a0][:, a1] * (1 - g) + y[a0][:, b1] * g) * (1 - f) + (y[b0][:, a1] * (1 - g) + y[b0][:, b1] * g) * f; y = np.where(w > 0, x / np.maximum(w, 1e-6), up)
    return y.astype(np.float32)
def image(name, x):
    m = bpy.data.images.get(name) or bpy.data.images.new(name, W, H, alpha=False, float_buffer=True, is_data=True); b = np.ones((H, W, 4), np.float32); b[..., :3] = x if x.ndim == 3 else x[..., None]; m.pixels.foreach_set(b.ravel()); m.update(); return m
S = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; R = S.render; R.resolution_x, R.resolution_y, R.resolution_percentage = W, H, 100; R.engine = "CYCLES"; S.cycles.samples = 1; R.film_transparent = True; R.use_compositing = True; R.compositor_device = "CPU"
R.image_settings.file_format = "OPEN_EXR"; R.image_settings.color_depth = "32"; R.image_settings.color_mode = "RGB"; S.view_settings.view_transform = "Raw"
ng = bpy.data.node_groups.new("d", "CompositorNodeTree"); S.compositing_node_group = ng; ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); out = ng.nodes.new("NodeGroupOutput"); dn = ng.nodes.new("CompositorNodeDenoise"); dn.inputs["HDR"].default_value = True; I = ng.nodes.new("CompositorNodeImage"); N = ng.nodes.new("CompositorNodeImage"); ng.links.new(I.outputs[0], dn.inputs["Image"]); ng.links.new(N.outputs[0], dn.inputs["Normal"]); ng.links.new(dn.outputs[0], out.inputs[0]); N.image = image("nrm", LM.fill(put(nrm), see))
def neighbours(sp=.03, sn=.35, plane=.008, k=32):
    p, n = pos[va].astype(np.float32), nrm[va].astype(np.float32); X = np.concatenate([p / sp, n / sn], 1); d, q = cKDTree(X, leafsize=24, compact_nodes=False, balanced_tree=False).query(X, k=k, workers=-1, distance_upper_bound=4); none = q == len(p); q[none] = 0; w = np.exp(-d.astype(np.float32) ** 2 / 2); w[none] = 0
    for s in np.array_split(np.arange(len(p)), 40): w[s] *= np.exp(-(((p[q[s]] - p[s][:, None]) * n[s][:, None]).sum(-1) / plane) ** 2 / 2)
    return q.astype(np.int32), w
Q, WT = neighbours(); print(f"{time.time() - T0:.1f}s 近い点の表", Q.shape, flush=True)
def settle(a, it=3, rel=.18):
    """近い点との重みつき平均を it 回。明るさの比が大きい所(影の縁)は混ぜない"""
    out = a.copy()
    for c in range(a.shape[2]):
        x = a[..., c][va]; e = np.sqrt(np.quantile(x, .9)) * .02 + 1e-5
        for _ in range(it):
            r, y = np.sqrt(x), np.empty_like(x)
            for s in np.array_split(np.arange(len(x)), 24): z = r[Q[s]]; o = r[s][:, None]; g = WT[s] * np.exp(-((z - o) / (rel * (z + o) + e)) ** 2 / 2); y[s] = (g * z * z).sum(1) / g.sum(1)
            x = y
        out[..., c][va] = x
    return out
for k in sys.argv[1:]:
    raw = np.maximum(LM.L(k)[..., :3], 0).astype(np.float32); a = pull_push(put(raw), see); res = np.zeros_like(raw)      # 3つの色は別々の光源なので、1色ずつ処理する
    for c in range(3):
        I.image = image("in", a[..., c]); p = os.path.join(WORK, f"tmp_{k}{c}.exr"); R.filepath = p; bpy.ops.render.render(write_still=True); q = bpy.data.images.load(p); q.colorspace_settings.is_data = True; b = np.empty(H * W * 4, np.float32); q.pixels.foreach_get(b); res[..., c][src] = b.reshape(H, W, 4)[..., 0][dst]; bpy.data.images.remove(q); os.remove(p)
    res = settle(np.maximum(res, 0)); np.save(os.path.join(WORK, f"den_{k}.npy"), res); print(k, f"{time.time() - T0:.1f}s 平均", raw[va].mean(0).round(4), "→", res[va].mean(0).round(4), flush=True)
