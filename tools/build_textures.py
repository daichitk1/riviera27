"""艇の質感。Poly Haven (CC0) の木目・布・革を、平均の色で割って「むら」だけにし、縦に8枚並べる。
tex_c.jpg: 1024角×8  値 = sqrt(比率*0.4) / tex_n.jpg: 512角×8  RG=法線 B=粗さの比"""
import os, sys, time
import numpy as np
from PIL import Image
from geo_common import RAW, ASSETS
T = os.path.join(RAW, "tex"); OUT = os.path.join(ASSETS, "yacht"); os.makedirs(OUT, exist_ok=True); t0 = time.time()
L = [("teak_veneer", 0, 1.25), ("walnut_veneer_02", 0, 1.9), ("oak_veneer_01", 1, 1.2), ("rough_linen", 0, 1.6), ("leather_white", 0, 1.3), None, ("terry_cloth", 0, 1.6), ("poly_wool_herringbone", 0, 1.3)]
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def marble(n=1024):          # 白地に灰と金の筋
    rng = np.random.default_rng(3); fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n); f = np.hypot(fx, fy); f[0, 0] = 1
    def noise(p, lo=1): s = np.fft.fft2(rng.normal(size=(n, n))) * np.where(f < lo, 0, f ** -p); a = np.fft.ifft2(s).real; return a / a.std()
    w1, w2, big = noise(1.9), noise(1.9), noise(2.2); y, x = np.mgrid[0:n, 0:n] / n; ph = 2 * np.pi * (2 * x + 1 * y) + w1 * 1.5; v = np.exp(-np.abs(np.sin(ph / 1)) * (16 + 8 * w2.clip(-1, 2))) * np.clip(.55 + .5 * big, 0, 1); ph2 = 2 * np.pi * (1 * x - 3 * y) + w2 * 1.9; v2 = np.exp(-np.abs(np.sin(ph2)) * 34) * np.clip(.35 + .5 * noise(2.0), 0, 1); cloud = .97 + .035 * noise(2.0); c = np.stack([cloud] * 3, -1) * (1 - np.stack([v * .42, v * .44, v * .45], -1)) * (1 - np.stack([v2 * .20, v2 * .29, v2 * .42], -1)); return c
C, N = [], []
for l in L:
    if l is None: C.append(marble()); N.append(np.dstack([np.full((512, 512), .5)] * 3)); continue
    n, r, g = l; a = lin(np.asarray(Image.open(os.path.join(T, n + "_c.jpg")).convert("RGB").resize((1024, 1024), Image.BICUBIC)) / 255.); a = np.rot90(a, r) if r else a
    if n in ("rough_linen", "terry_cloth", "poly_wool_herringbone", "leather_white"): a = np.repeat((a @ [.3, .59, .11])[..., None], 3, -1)
    C.append(np.clip(a / a.mean((0, 1)), .02, 4) ** g); nr = np.asarray(Image.open(os.path.join(T, n + "_n.jpg")).convert("RGB").resize((512, 512), Image.BOX)) / 255.; ro = np.asarray(Image.open(os.path.join(T, n + "_r.jpg")).convert("L").resize((512, 512), Image.BOX)) / 255.
    if r: nr = np.rot90(nr, r); x, y = nr[..., 0] - .5, nr[..., 1] - .5; nr = np.dstack([.5 - y, .5 + x, nr[..., 2]]); ro = np.rot90(ro, r)
    N.append(np.dstack([nr[..., 0], nr[..., 1], np.clip(ro / ro.mean() * .5, 0, 1)]))
c = np.concatenate([x / x.mean((0, 1)) if i != 5 else x for i, x in enumerate(C)]); Image.fromarray(np.round(np.sqrt(np.clip(c * .4, 0, 1)) * 255).astype(np.uint8)).save(os.path.join(OUT, "tex_c.jpg"), quality=86, subsampling=0, optimize=True); Image.fromarray(np.round(np.clip(np.concatenate(N), 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "tex_n.jpg"), quality=88, subsampling=0, optimize=True)
print({f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in ("tex_c.jpg", "tex_n.jpg")}, "KB", f"{time.time()-t0:.1f}s")
