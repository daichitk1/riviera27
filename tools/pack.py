"""数値の配列を1枚のPNG(8bitグレー)に詰める。ブラウザ側は web/src/pack.js が読む。
圧縮が効くように、差分をとってから上位・下位バイトを分ける。"""
import json, os, zlib, struct
import numpy as np


def _png(raw, path, w=4096):
    n = len(raw); h = max(1, (n + w - 1) // w); a = np.zeros((h, w + 1), np.uint8); a[:, 1:] = np.frombuffer(raw + b"\0" * (h * w - n), np.uint8).reshape(h, w)
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + c(b"IDAT", zlib.compress(a.tobytes(), 9)) + c(b"IEND", b""))


def pack(path, arrays, meta=None):
    """arrays: {name: (np.ndarray, 差分をとるか)}。2次元なら列ごとに差分・分離する"""
    head, body, off = {}, [], 0
    for k, (a, delta) in arrays.items():
        a = np.ascontiguousarray(a); b = a.reshape(len(a), -1) if a.ndim > 1 else a.reshape(-1, 1); u = b.astype({1: np.uint8, 2: np.uint16, 4: np.uint32}[a.dtype.itemsize]) if a.dtype.kind != "f" else b.view(np.uint32)
        cols = []
        for c in range(b.shape[1]):
            v = u[:, c]
            if delta and len(v): v = np.diff(v, prepend=v.dtype.type(0))
            if a.dtype.itemsize == 1: cols.append(v.tobytes())
            else:
                by = v.astype(v.dtype).view(np.uint8).reshape(-1, a.dtype.itemsize)
                cols += [by[:, i].tobytes() for i in range(a.dtype.itemsize)]
        s = b"".join(cols); head[k] = [a.dtype.kind + str(a.dtype.itemsize), len(a), b.shape[1], int(bool(delta)), off]; body.append(s); off += len(s)
    j = json.dumps({"a": head, "m": meta or {}}, separators=(",", ":"), ensure_ascii=True).encode(); raw = struct.pack("<II", 0x37325652, len(j)) + j + b"".join(body)
    _png(raw, path); print(os.path.basename(path), f"{len(raw)/1e6:.2f}MB -> {os.path.getsize(path)/1e6:.2f}MB", {k: v[1] for k, v in head.items()} if len(head) < 12 else len(head), flush=True)
