// tools/pack.py が作る「配列入りPNG」を読む。canvas を通さないので、画素が書き換えられる環境でも値が崩れない。
export async function inflate(u8) {
  const s = new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}
export async function pngGray(buf) {          // 8bit。フィルタ0(グレー)のほか、通常のRGBも復元する
  const b = new Uint8Array(buf), dv = new DataView(b.buffer, b.byteOffset); let p = 8, w = 0, h = 0, ct = 0; const parts = [];
  while (p < b.length) { const n = dv.getUint32(p), t = String.fromCharCode(b[p + 4], b[p + 5], b[p + 6], b[p + 7]); if (t === 'IHDR') { w = dv.getUint32(p + 8); h = dv.getUint32(p + 12); ct = b[p + 17]; } if (t === 'IDAT') parts.push(b.subarray(p + 8, p + 8 + n)); p += 12 + n; }
  let z = parts[0]; if (parts.length > 1) { z = new Uint8Array(parts.reduce((a, q) => a + q.length, 0)); let o = 0; for (const q of parts) { z.set(q, o); o += q.length; } }
  const raw = await inflate(z), bpp = ct === 2 ? 3 : ct === 6 ? 4 : 1, st = w * bpp, out = new Uint8Array(st * h);
  for (let y = 0, q = 0; y < h; y++) {
    const f = raw[q++], o = y * st; if (f === 0) { out.set(raw.subarray(q, q + st), o); q += st; continue; }
    for (let i = 0; i < st; i++) { const a = i >= bpp ? out[o + i - bpp] : 0, u = y ? out[o - st + i] : 0, c = i >= bpp && y ? out[o - st + i - bpp] : 0; let v = raw[q++]; if (f === 1) v += a; else if (f === 2) v += u; else if (f === 3) v += (a + u) >> 1; else { const pa = Math.abs(u - c), pb = Math.abs(a - c), pc = Math.abs(a + u - 2 * c); v += pa <= pb && pa <= pc ? a : pb <= pc ? u : c; } out[o + i] = v; }
  }
  return { w, h, bpp, data: out };
}
const T = { u1: Uint8Array, u2: Uint16Array, u4: Uint32Array, i1: Int8Array, i2: Int16Array, i4: Int32Array, f4: Float32Array };
export async function unpack(buf) {
  const { data } = await pngGray(buf), dv = new DataView(data.buffer); if (dv.getUint32(0, true) !== 0x37325652) throw new Error('データの形式が違います');
  const n = dv.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(data.subarray(8, 8 + n))), base = 8 + n, out = {};
  for (const k in head.a) {
    const [t, len, cols, delta, off] = head.a[k], sz = +t[1], A = new T[t](len * cols), U = sz === 1 ? new Uint8Array(A.buffer) : sz === 2 ? new Uint16Array(A.buffer) : new Uint32Array(A.buffer), mask = sz === 1 ? 255 : sz === 2 ? 65535 : 0xffffffff; let o = base + off;
    for (let c = 0; c < cols; c++) { let prev = 0; for (let i = 0; i < len; i++) { let v = data[o + i]; if (sz > 1) v |= data[o + i + len] << 8; if (sz > 2) v |= (data[o + i + 2 * len] << 16) | (data[o + i + 3 * len] << 24); if (delta) { v = (v + prev) & mask; prev = v; } U[i * cols + c] = v; } o += len * sz; }
    out[k] = A;
  }
  out.meta = head.m; return out;
}
