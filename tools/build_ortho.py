"""地形タイルに貼る航空写真(IGN BD ORTHO)。近い所は1m、遠い所は2〜4m。海の色が岸壁に出ないよう陸の色を外へ広げる"""
import json, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy import ndimage as ndi
from PIL import Image
from geo_common import *
OUT = os.path.join(ASSETS, "world", "ortho"); os.makedirs(OUT, exist_ok=True)
tiles = json.load(open(os.path.join(WORK, "tiles.json"))); TS = 1024
def one(t):
    O = np.load(os.path.join(RAW, "ortho1.npy"), mmap_mode="r"); L = np.load(os.path.join(WORK, "land2.npy"), mmap_mode="r"); tx, tz, *_, r = t
    res = 1024 if r < 1250 else 512 if r < 4200 else 256; mpp = TS / res; pad = 64; a, b = tz * TS - pad, tx * TS - pad; n = TS + 2 * pad
    j = np.clip(np.arange(a, a + n), 0, O.shape[0] - 1); i = np.clip(np.arange(b, b + n), 0, O.shape[1] - 1); C = np.asarray(O[j[0]:j[-1] + 1, i[0]:i[-1] + 1]); C = C[j - j[0]][:, i - i[0]].astype(np.float32)
    lj, li = np.clip(j // 2, 0, L.shape[0] - 1), np.clip(i // 2, 0, L.shape[1] - 1); M = np.asarray(L[lj[0]:lj[-1] + 1, li[0]:li[-1] + 1])[lj - lj[0]][:, li - li[0]]
    M = ndi.binary_erosion(M, iterations=2) & ~((C.min(2) > 250)); lum = C @ np.array([.3, .59, .11], np.float32)
    # 陰を少し起こす(実写の昼の影が夕方の光と食い違わないように)
    k = np.clip(lum / 95, 0, 1); k = k * k * (3 - 2 * k); g = 1 + 0.75 * (1 - k); C = C * g[..., None]; C[..., 2] *= 1 - 0.10 * (1 - k)
    # プライバシー処理で粗い升目になっている大公宮殿まわりは、ならして目立たせない
    px, pz = ll2xz(7.4203, 43.7314); X = X0 + (i + .5); Z = Z0 + (j + .5); d = np.hypot(X[None, :] - px, Z[:, None] - pz); w = np.clip((150 - d) / 40, 0, 1)
    if w.max() > 0: B = ndi.gaussian_filter(C, (9, 9, 0)) + np.random.default_rng(3).normal(0, 7, C.shape[:2])[..., None]; C = C * (1 - w[..., None]) + B * w[..., None]
    if M.any() and not M.all(): q = ndi.distance_transform_edt(~M, return_distances=False, return_indices=True); C = C[q[0], q[1]]
    p = mpp; box = (pad - p, pad - p, pad + TS + p, pad + TS + p); im = Image.fromarray(np.clip(C, 0, 255).astype(np.uint8)).resize((res, res), Image.LANCZOS if res < 1024 else Image.BICUBIC, box=box)
    f = f"{tx}_{tz}.jpg"; im.save(os.path.join(OUT, f), quality=80 if res == 1024 else 78, optimize=True, progressive=False); return [tx, tz, res, os.path.getsize(os.path.join(OUT, f))]
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(one, tiles))
    json.dump([r[:3] for r in R], open(os.path.join(ASSETS, "world", "ortho.json"), "w")); print("ortho", len(R), "枚", {k: sum(1 for r in R if r[2] == k) for k in (1024, 512, 256)}, f"{sum(r[3] for r in R)/1e6:.1f}MB")
