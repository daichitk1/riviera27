// 試験用: PNG(8bit RGB)の復号と、航行データの読み込み
import fs from 'node:fs'; import zlib from 'node:zlib'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { Nav } from '../web/src/grids.js';
export const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
export function png(file) {
  const b = fs.readFileSync(file); let p = 8, w, h, ct, idat = [];
  while (p < b.length) { const n = b.readUInt32BE(p), t = b.toString('latin1', p + 4, p + 8), d = b.subarray(p + 8, p + 8 + n); if (t === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); ct = d[9]; } if (t === 'IDAT') idat.push(d); p += 12 + n; }
  const bpp = ct === 2 ? 3 : ct === 6 ? 4 : 1, raw = zlib.inflateSync(Buffer.concat(idat)), st = w * bpp, out = new Uint8Array(st * h);
  for (let y = 0, q = 0; y < h; y++) { const f = raw[q++]; for (let i = 0; i < st; i++) { const a = i >= bpp ? out[y * st + i - bpp] : 0, u = y ? out[(y - 1) * st + i] : 0, c = i >= bpp && y ? out[(y - 1) * st + i - bpp] : 0; let v = raw[q++]; if (f === 1) v += a; else if (f === 2) v += u; else if (f === 3) v += (a + u) >> 1; else if (f === 4) { const pa = Math.abs(u - c), pb = Math.abs(a - c), pc = Math.abs(a + u - 2 * c); v += pa <= pb && pa <= pc ? a : pb <= pc ? u : c; } out[y * st + i] = v & 255; } }
  return { w, h, data: out };
}
export function loadNav() { const d = path.join(ROOT, 'web/assets/world'), meta = JSON.parse(fs.readFileSync(path.join(d, 'nav.json'))), im = {}; for (const k of ['sea', 'herc', 'depth', 'shelter']) im[k] = png(path.join(d, `nav_${k}.png`)).data; return new Nav(meta, im); }
export function rep(name, ok, info = '') { console.log(`${ok ? '合格' : '不合格'}  ${name}${info ? '  … ' + info : ''}`); if (!ok) process.exitCode = 1; return ok; }
