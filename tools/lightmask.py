"""焼き込んだ絵のうち、実際に見える点だけを選ぶ。denoise.py と export_yacht.py が同じ判定を使う"""
import os
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from geo_common import WORK
L = lambda k: np.load(os.path.join(WORK, f"bake_{k}.npy"))
def islands(F, n):       # 辺でつながった三角形ごとの番号
    return connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)), False)[1][F[:, 0]]
def behind_lamps(D, pos):
    """埋め込み灯(材質名の末尾が x の円板)の裏に隠れた天井。灯具に触れるほど近いので極端に明るく計算され、ノイズ除去で周りへにじむ"""
    F = np.concatenate([D["f"][r[2]:r[2] + r[3]] for r in D["r"] if str(D["mats"][r[1]]).startswith("lamp") and str(D["mats"][r[1]]).endswith("x")]); g = islands(F, len(D["v"])); out = np.zeros(pos.shape[:2], bool)
    for k in np.unique(g):
        q = D["v"][F[g == k]].reshape(-1, 3); c = (q.min(0) + q.max(0)) / 2; r = (q.max(0) - q.min(0)).max() / 2; out |= (np.hypot(pos[..., 0] - c[0], pos[..., 1] + c[2]) < r + .026) & (np.abs(pos[..., 2] - c[1] - .003) < .0024)
    return out
def load(D):
    """位置、法線、見える点。まわりが裏面ばかりの点(部品の中)、4cm以内をほぼふさがれた点(家具の裏)、どの光もまったく届かない点(天井裏などの閉じた空間)、灯具の裏を除く"""
    pos, nrm = L("position"), L("normal"); nrm = nrm * 2 - 1 if nrm.min() >= 0 else nrm; ok = np.abs(pos).sum(-1) > 0; va = ok & (L("v")[..., 0] < .5) & (L("o")[..., 0] > .06) & (sum(L(k).sum(-1) for k in ("a", "b", "c", "col")) > 1e-4) & ~behind_lamps(D, pos)
    print("見える点", int(va.sum()), "/", int(ok.sum())); return pos, nrm, va
def fill(a, va):         # 島の外へ、展開図でいちばん近い点の値を広げる(補間とミップマップのにじみ対策)
    j, i = ndi.distance_transform_edt(~va, return_distances=False, return_indices=True); return a[j, i]
def filler(pos, nrm, va):
    """隠れた点は、船内の空間でいちばん近い、同じ向きの見える点の値で埋める。展開図で隣の島は別の部品なので使わない。そのあと島の外へ広げる"""
    ok = np.abs(pos).sum(-1) > 0; hid = ok & ~va; X = lambda m: np.concatenate([pos[m] / .03, nrm[m] / .35], 1).astype(np.float32); q = cKDTree(X(va), leafsize=24, compact_nodes=False, balanced_tree=False).query(X(hid), workers=-1)[1]
    def f(a): o = a.copy(); o[hid] = a[va][q]; return fill(o, ok)
    return f
