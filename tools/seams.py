"""焼き込みの展開図は、なめらかにつながる面でも途中で島が分かれる。島の外側の余白へ、継ぎ目の向こう側の明るさを写しておき、
描画のときの補間が継ぎ目をまたいで途切れないようにする。折れ目(法線がそろわない所)と、見えない面どうしはつなげない。"""
import numpy as np
from scipy import ndimage as ndi

class Seams:
    def __init__(self, D, ok, va):
        v, n, f, u = D["v"], D["n"], D["f"], D["u1"]; H, W = ok.shape; px = u * [W, H]; self.shape = ok.shape
        ab, ac = px[f[:, 1]] - px[f[:, 0]], px[f[:, 2]] - px[f[:, 0]]; f = f[np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) > 1e-4]      # 展開図に載っていない面(ガラスなど)を除く
        P = np.unique(np.round(v * 2000).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); a, b, c = np.concatenate([f, f[:, [1, 2, 0]], f[:, [2, 0, 1]]]).T; sw = P[a] > P[b]; a, b = np.where(sw, b, a), np.where(sw, a, b)
        o = np.argsort(P[a] * (P.max() + 1) + P[b], kind="stable"); cd = (P[a] * (P.max() + 1) + P[b])[o]; x, y = o[:-1], o[1:]
        q = (cd[1:] == cd[:-1]) & (P[a[x]] != P[b[x]]) & ((np.abs(px[a[x]] - px[a[y]]).max(1) > .01) | (np.abs(px[b[x]] - px[b[y]]).max(1) > .01)) & ((n[a[x]] * n[a[y]]).sum(1) > .95) & ((n[b[x]] * n[b[y]]).sum(1) > .95); x, y = np.r_[x[q], y[q]], np.r_[y[q], x[q]]; self.n = int(q.sum())
        ln = lambda e: np.linalg.norm(px[a[e]] - px[b[e]], axis=1); S = np.array([.2, .6, 1., 1.4]); k = np.clip(np.ceil(np.maximum(ln(x), ln(y)) * 2), 2, 4000).astype(int); r = np.repeat(np.arange(len(x)), k); t = (np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k) + .5) / k[r]
        def point(e, s):     # 辺 e の上の点から、内側へ s 点ぶん入った所
            A, d = px[a[e]], px[b[e]] - px[a[e]]; p = np.stack([-d[:, 1], d[:, 0]], 1); p *= np.where((p * (px[c[e]] - A)).sum(1, keepdims=True) < 0, -1, 1) / np.maximum(np.linalg.norm(p, axis=1, keepdims=True), 1e-6); return A[r] + d[r] * t[:, None] + p[r] * s
        rt = np.clip(ln(y) / np.maximum(ln(x), 1e-6), .3, 3)[r][:, None]; T = np.concatenate([point(x, -s) for s in S]); self.src = np.concatenate([point(y, s * rt) for s in S]); w = np.repeat(np.exp(-(S / .6) ** 2), len(r))
        j, i = np.floor(T[:, 1]).astype(int), np.floor(T[:, 0]).astype(int); g = (j >= 0) & (j < H) & (i >= 0) & (i < W); g[g] &= ~ok[j[g], i[g]]; g &= self.at(va.astype(np.float32), self.src) > .6
        self.src, self.w = self.src[g], w[g]; self.to = j[g] * W + i[g]; self.den = np.bincount(self.to, self.w, H * W).reshape(H, W); print("継ぎ目", self.n, "余白", int((self.den > 0).sum()), "点")
    def at(self, img, p): return ndi.map_coordinates(img, [p[:, 1] - .5, p[:, 0] - .5], order=1, mode="nearest")
    def gutter(self, a):
        """a: 見えない所や余白まで埋めた絵 (H,W,C)。継ぎ目の外側の余白だけを書きかえて返す"""
        out = a.copy(); m = self.den > 0
        for c in range(a.shape[2]): out[..., c][m] = np.bincount(self.to, self.w * self.at(a[..., c], self.src), m.size).reshape(m.shape)[m] / self.den[m]
        return out
