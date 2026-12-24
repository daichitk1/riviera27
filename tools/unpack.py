"""pack.py で詰めた PNG を読み戻す(確認用)"""
import json, struct, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
def unpack(path):
    raw = np.asarray(Image.open(path)).tobytes(); m, n = struct.unpack("<II", raw[:8]); assert m == 0x37325652; h = json.loads(raw[8:8 + n]); b = 8 + n; o = {}
    for k, (t, ln, cols, delta, off) in h["a"].items():
        sz = int(t[1:]); C = []
        for c in range(cols):
            p = b + off + c * ln * sz; by = np.frombuffer(raw, np.uint8, ln * sz, p).reshape(sz, ln).T if sz > 1 else np.frombuffer(raw, np.uint8, ln, p); u = {1: np.uint8, 2: np.uint16, 4: np.uint32}[sz]
            v = np.ascontiguousarray(by).view(u).ravel().copy() if sz > 1 else by.copy()
            if delta: v = np.cumsum(v.astype(np.uint64)).astype(u)
            C.append(v)
        a = np.stack(C, 1) if cols > 1 else C[0]; o[k] = np.ascontiguousarray(a).view(t if t[0] != "f" else "f4").reshape(a.shape)
    return o, h["m"]
