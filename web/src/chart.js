// 海図。航行データ(岸までの距離と水深)から下絵を1度だけ描き、航程カードと操縦席の画面で使い回す。実際の航海には使えない。
import { KN } from './boat.js';
export const PLACES = [
  { n: 'モナコ', x: 4560, z: -3620, a: 'l' }, { n: 'エズ', max: 20, x: 220, z: -2560, a: 'c', dot: 1 }, { n: 'ボーリュー', max: 20, x: -2650, z: -620, a: 'l' }, { n: 'カップ・フェラ', x: -3380, z: 2300, a: 'c' }, { n: 'ヴィルフランシュ', x: -4660, z: -120, a: 'r' }, { n: 'ニース', x: -6200, z: 1250, a: 'c' }, { n: 'カップ・ダイ', max: 20, x: 2800, z: -2300, a: 'c' },
];
const PAL = {
  day: { land: [233, 226, 205], edge: [128, 116, 92], d: [[2, 150, 199, 214], [5, 172, 212, 224], [10, 192, 224, 233], [20, 210, 234, 240], [50, 226, 242, 246], [1e9, 240, 249, 251]] },
  night: { land: [58, 56, 44], edge: [128, 122, 92], d: [[2, 12, 58, 74], [5, 11, 50, 66], [10, 10, 42, 57], [20, 9, 34, 48], [50, 7, 26, 38], [1e9, 5, 19, 29]] },
};
function base(nav, g, pal) {
  const c = document.createElement('canvas'); c.width = g.w; c.height = g.h; const x = c.getContext('2d'), im = x.createImageData(g.w, g.h), D = im.data, P = PAL[pal];
  for (let j = 0, k = 0; j < g.h; j++) for (let i = 0; i < g.w; i++, k++) {
    const d = g.d[k], o = k * 4; let q; if (d < 0) q = d > -g.res * 1.3 ? P.edge : P.land; else { const m = Math.min(nav.depth(g.x0 + (i + .5) * g.res, g.z0 + (j + .5) * g.res), .5 + d * .5); q = P.d.find(e => m < e[0]).slice(1); }
    D[o] = q[0]; D[o + 1] = q[1]; D[o + 2] = q[2]; D[o + 3] = 255;
  }
  x.putImageData(im, 0, 0); return c;
}
export class Chart {
  constructor(nav) { this.nav = nav; this.b = {}; }
  layer(which, pal) { const k = which + pal; return this.b[k] || (this.b[k] = base(this.nav, this.nav[which], pal)); }
  // 画面の中心(cx,cz)、1画素あたりmpp(m)、上向きの方位rot。draw は地理座標のまま描ける
  paint(x, w, h, { cx, cz, mpp, rot = 0, pal = 'day', at = [.5, .5] }, draw) {
    x.save(); x.beginPath(); x.rect(0, 0, w, h); x.clip(); x.fillStyle = `rgb(${PAL[pal].d.at(-1).slice(1)})`; x.fillRect(0, 0, w, h); x.translate(w * at[0], h * at[1]); x.rotate(-rot); x.scale(1 / mpp, 1 / mpp); x.translate(-cx, -cz); x.imageSmoothingEnabled = true;
    const s = this.nav.sea, L = this.layer('sea', pal), W = s.w * s.res, D = s.h * s.res, E = 9000; x.drawImage(L, s.x0, s.z0, W, D); if (mpp > 9) { const i = 14, j = s.h - 14, q = 12; x.drawImage(L, i, 0, 1, s.h, s.x0 - E, s.z0, E + i * s.res, D); x.drawImage(L, s.w - i, 0, 1, s.h, s.x0 + W - i * s.res, s.z0, E, D); x.drawImage(L, 0, j, s.w, 1, s.x0, s.z0 + j * s.res, W, E); x.drawImage(L, i, i, 1, 1, s.x0 - E, s.z0 - E, W + E * 2, E + q); } if (mpp <= 6) { const q = this.nav.herc; x.drawImage(this.layer('herc', pal), q.x0, q.z0, q.w * q.res, q.h * q.res); } draw?.(x, mpp); x.restore();
  }
  route(x, path, mpp, color, wd = 2, from = 0) { x.strokeStyle = color; x.lineWidth = wd * mpp; x.lineJoin = x.lineCap = 'round'; x.beginPath(); let f = 1; for (let i = path.idx(from); i < path.P.length; i += 4) { const p = path.P[i]; f ? x.moveTo(p.x, p.z) : x.lineTo(p.x, p.z); f = 0; } const e = path.P.at(-1); x.lineTo(e.x, e.z); x.stroke(); }
  ship(x, b, mpp, color, px = 13) { x.save(); x.translate(b.x, b.z); x.rotate(b.psi); const s = Math.max(px * mpp, 27) / 2; x.fillStyle = color; x.beginPath(); x.moveTo(0, -s * 1.15); x.quadraticCurveTo(s * .52, -s * .3, s * .42, s); x.lineTo(-s * .42, s); x.quadraticCurveTo(-s * .52, -s * .3, 0, -s * 1.15); x.fill(); x.restore(); }
}
export { KN };
// ---- 海図机に広げる紙の海図 ----
const NAMES = [['モナコ', 'Monaco', 4380, -4020], ['カップ・ダイ', 'Cap d’Ail', 2700, -2560], ['エズ', 'Èze', 60, -2330], ['ボーリュー', 'Beaulieu', -2500, -1180], ['ヴィルフランシュ', 'Villefranche', -4900, -1020], ['ニース', 'Nice', -6150, 700], ['カップ・|フェラ', 'Cap Ferrat', -3300, 1500]];
export const SHEET_TEXT = 'モナコからヴィルフランシュへエルキュール港湾カップ・ダイエズボーリューニースフェラ地中海縮尺水深はメートル。囲みは停泊中の船ゲーム用の海図です。実際の航海には使えません錨地北°′';
// 900×340mm の紙。左に航程の全体、右に湾と港の分図。x は mm の座標で描ける2Dコンテキスト、px はそのときの1mmあたりの画素(横,縦)
export function sheet(x, chart, path, lights = [], px = [1.14, 1.5]) {
  const J = '"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif', L = '"Cormorant Garamond","Times New Roman",serif', INK = '#2a3238', MG = '#b5195f', nav = chart.nav, M = nav.meta, LV = [5, 10, 20, 50, 100, 200, 400];
  const T = (s, u, v, h, { f = J, w = 500, a = 'center', c = INK, halo = 0, it = '' } = {}) => { x.font = `${it} ${w} ${h}px ${f}`; x.textAlign = a; x.textBaseline = 'middle'; if (halo) { x.lineJoin = 'round'; x.lineWidth = halo; x.strokeStyle = 'rgba(243,238,222,.85)'; x.strokeText(s, u, v); } x.fillStyle = c; x.fillText(s, u, v); const q = x.measureText(s).width, k = a === 'center' ? q / 2 : a === 'right' ? q : 0; return [u - k - 2, v - h * .6, u - k + q + 2, v + h * .6]; };
  const line = (P, w, c, d = []) => { x.lineWidth = w; x.strokeStyle = c; x.setLineDash(d); x.lineCap = d.length ? 'butt' : 'round'; x.lineJoin = 'round'; x.beginPath(); P.forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])); x.stroke(); x.setLineDash([]); };
  const dep = (X, Z) => { const d = nav.dist(X, Z); return d < 0 ? -1 : Math.min(nav.depth(X, Z), .5 + d * .5); };
  const plan = (X, Y, w, h, mpp, cx, cz, o) => {
    const U = p => w / 2 + (p.x - cx) / mpp, V = p => h / 2 + (p.z - cz) / mpp, W = (u, v) => [cx + (u - w / 2) * mpp, cz + (v - h / 2) * mpp], B = []; x.save(); x.translate(X, Y); chart.paint(x, w, h, { cx, cz, mpp }); x.beginPath(); x.rect(0, 0, w, h); x.clip();
    { // 等深線
      const a = Math.round(w * px[0]), b = Math.round(h * px[1]), cv = document.createElement('canvas'); cv.width = a; cv.height = b; const g = cv.getContext('2d'), im = g.createImageData(a, b), D = im.data, lv = new Int8Array(a * b); for (let j = 0, k = 0; j < b; j++) for (let i = 0; i < a; i++, k++) { const q = W((i + .5) / a * w, (j + .5) / b * h), d = nav.sea.has(q[0], q[1]) ? dep(q[0], q[1]) : -1; lv[k] = d < 0 ? -1 : LV.filter(e => d >= e).length; }
      for (let j = 0, k = 0; j < b - 1; j++) for (let i = 0; i < a; i++, k++) { if (i > a - 2 || lv[k] < 0) continue; const e = lv[k + 1], f = lv[k + a]; if ((e >= 0 && e !== lv[k]) || (f >= 0 && f !== lv[k])) { D[k * 4] = 74; D[k * 4 + 1] = 128; D[k * 4 + 2] = 152; D[k * 4 + 3] = px[0] < 2 ? 105 : 150; } } g.putImageData(im, 0, 0); x.drawImage(cv, 0, 0, w, h);
    }
    // 航路。向きを添え、終わりに錨の印
    const R = path.P.filter((_, i) => i % 3 === 0 || i > path.P.length - 2).map(p => [U(p), V(p)]); line(R, o.rw || 1.5, MG, [7, 2.6]);
    for (const k of o.at || []) { const q = path.at(path.sOf(k)), h1 = q.h, u = U(q), v = V(q); x.save(); x.translate(u, v); x.rotate(h1); x.fillStyle = MG; x.beginPath(); x.moveTo(0, -4.4); x.lineTo(2.9, 3); x.lineTo(0, 1.5); x.lineTo(-2.9, 3); x.fill(); x.restore(); const s = Math.sin(h1) < 0 ? 1 : -1; x.save(); x.translate(u, v); x.rotate(h1 + s * Math.PI / 2); T(String(Math.round((h1 * 180 / Math.PI + 360) % 360)).padStart(3, '0') + '°', 0, s * -7.4 * (o.side || 1), 7.6, { f: L, c: MG, halo: 2 }); x.restore(); B.push([u - 13, v - 13, u + 13, v + 13]); }
    { const e = path.P.at(-1), u = U(e), v = V(e), k = o.k || 1; x.save(); x.translate(u, v); x.scale(k, k); x.strokeStyle = x.fillStyle = MG; x.lineWidth = 1.3; x.beginPath(); x.arc(0, -5.6, 1.5, 0, 7); x.moveTo(0, -4); x.lineTo(0, 6); x.moveTo(-3, -2); x.lineTo(3, -2); x.moveTo(-5, 2.4); x.quadraticCurveTo(-4, 6, 0, 6.2); x.quadraticCurveTo(4, 6, 5, 2.4); x.stroke(); x.restore(); B.push([u - 9 * k, v - 10 * k, u + 9 * k, v + 10 * k]); }
    for (const q of lights) { const u = U(q), v = V(q); if (u < 0 || v < 0 || u > w || v > h) continue; x.save(); x.translate(u, v); x.fillStyle = q.c; x.globalAlpha = .85; x.beginPath(); x.moveTo(0, 0); x.quadraticCurveTo(5, -3, 9.5, -10); x.quadraticCurveTo(2.4, -7, 0, 0); x.fill(); x.globalAlpha = 1; x.fillStyle = INK; x.beginPath(); x.arc(0, 0, 1.15, 0, 7); x.fill(); x.restore(); B.push([u - 4, v - 11, u + 11, v + 4]); }
    o.draw?.(U, V, B);
    // 水深の数字。文字や記号に重なる所と、浅すぎる所は書かない
    const st = o.st || [31, 21]; let n = 0; for (let v = st[1] * .6; v < h - 5; v += st[1]) for (let u = st[0] * (.35 + .5 * (n & 1)), t = n++; u < w - 8; u += st[0]) { const r = Math.sin(u * 12.9 + v * 78.2 + t) * 43758.5, a = u + (r - Math.floor(r) - .5) * st[0] * .55, r2 = r * 1.7, b = v + (r2 - Math.floor(r2) - .5) * st[1] * .55, q = W(a, b), d = dep(q[0], q[1]); if (!nav.sea.has(q[0], q[1]) || d < 2 || nav.dist(q[0], q[1]) < 5 * mpp || a < 9 || b < 6 || a > w - 10 || b > h - 6 || B.some(e => a + 6 > e[0] && a - 6 < e[2] && b + 4 > e[1] && b - 4 < e[3]) || R.some(p => Math.abs(p[0] - a) < 8 && Math.abs(p[1] - b) < 6)) continue; T(String(Math.round(d)), a, b, 6.6, { f: L, c: '#3d5866' }); }
    x.restore(); x.lineWidth = .8; x.strokeStyle = INK; x.strokeRect(X, Y, w, h);
  };
  x.fillStyle = '#f4efe1'; x.fillRect(0, 0, 900, 340);
  // 全体。枠に緯度と経度を1分ごとに刻む
  const X = 19, Y = 17, w = 478, h = 306, mpp = 28, cx = -120, cz = -40; plan(X, Y, w, h, mpp, cx, cz, { at: [17.5, 24.5, 29, 33], draw: (U, V, B) => {
    for (const [a, b, X, Z] of NAMES) { const u = U({ x: X }), v = V({ z: Z }); const q = a.split('|'); q.forEach((s, i) => B.push(T(s, u, v + i * 11.5, q[1] ? 10 : 11, { halo: 2.4, w: 700 }))); B.push(T(b, u, v + q.length * 10.8 - .6, 8.4, { f: L, it: 'italic', halo: 2 })); }
    B.push(T('地 中 海', 300, 206, 15, { c: '#4c7488', w: 500 }), T('Mer Méditerranée', 300, 220, 11, { f: L, it: 'italic', c: '#4c7488' }));
    const u = 412, v = 226, r = 38; B.push([u - r - 6, v - r - 8, u + r + 6, v + r + 6]); x.save(); x.translate(u, v); x.strokeStyle = x.fillStyle = MG; x.lineWidth = .7; for (const q of [r, r * .74]) { x.beginPath(); x.arc(0, 0, q, 0, 7); x.stroke(); } for (let i = 0; i < 72; i++) { const a = i * Math.PI / 36, q = i % 6 ? i % 2 ? 1.6 : 3 : 5; x.beginPath(); x.moveTo(Math.sin(a) * r, -Math.cos(a) * r); x.lineTo(Math.sin(a) * (r - q), -Math.cos(a) * (r - q)); x.stroke(); } for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, q = i & 1 ? r * .40 : r * .72; x.save(); x.rotate(a); x.beginPath(); x.moveTo(0, -q); x.lineTo(r * .085, -r * .085 * 2.2); x.lineTo(0, 0); x.fill(); x.beginPath(); x.moveTo(0, -q); x.lineTo(-r * .085, -r * .085 * 2.2); x.lineTo(0, 0); x.stroke(); x.restore(); } T('北', 0, -r - 5.4, 8.4, { c: MG, w: 700 }); x.restore();
  } });
  const lat = v => (M.lat0 - (cz + (v - Y - h / 2) * mpp) / M.mLat) * 60, lon = u => (M.lon0 + (cx + (u - X - w / 2) * mpp) / M.mLon) * 60, vL = a => Y + h / 2 + ((M.lat0 - a / 60) * M.mLat - cz) / mpp, uL = a => X + w / 2 + ((a / 60 - M.lon0) * M.mLon - cx) / mpp, dm = a => `${Math.floor(a / 60 + 1e-6)}°${String(Math.round(a % 60) % 60).padStart(2, '0')}′`; x.lineWidth = .6; x.strokeStyle = INK; x.strokeRect(X - 3, Y - 3, w + 6, h + 6);
  for (let a = Math.floor(lat(Y + h)); a < lat(Y); a++) { const p = Math.min(Y + h, vL(a)), q = Math.max(Y, vL(a + 1)); if (a & 1) for (const u of [X - 3, X + w]) { x.fillStyle = INK; x.fillRect(u, q, 3, p - q); } if (a % 2 === 0 && p < Y + h - 1) for (const [u, r] of [[X - 8.6, -1], [X + w + 8.6, 1]]) { x.save(); x.translate(u, p); x.rotate(r * Math.PI / 2); T(dm(a), 0, 0, 7.6, { f: L }); x.restore(); } }
  for (let a = Math.floor(lon(X)); a < lon(X + w); a++) { const p = Math.max(X, uL(a)), q = Math.min(X + w, uL(a + 1)); if (a & 1) for (const v of [Y - 3, Y + h]) { x.fillStyle = INK; x.fillRect(p, v, q - p, 3); } if (a % 2 === 0 && p > X + 1) for (const v of [Y - 8, Y + h + 8.4]) T(dm(a), p, v, 7.6, { f: L }); }
  // 分図
  plan(516, 14, 178, 312, 10, -4490, 1080, { rw: 1.8, k: 1.35, st: [30, 23], at: [33.4, 35.6], draw: (U, V, B) => { B.push(T('ヴィルフランシュ湾', 89, 296, 12.5, { w: 700, halo: 3 }), T('錨地', U({ x: -4430 }) + 17, V({ z: 580 }), 9, { c: MG, halo: 2, a: 'left' })); } });
  plan(706, 14, 180, 190, 6, 4652, -3208, { rw: 1.8, st: [32, 24], at: [4.4, 12], draw: (U, V, B) => { B.push(T('エルキュール港', 90, 176, 12.5, { w: 700, halo: 3 })); } });
  T('モナコから', 706, 226, 17, { a: 'left', w: 700 }); T('ヴィルフランシュへ', 706, 246, 17, { a: 'left', w: 700 }); T('RIVIERA 27', 886, 225, 13, { f: L, a: 'right', c: MG }); line([[706, 260], [886, 260]], .7, INK); T('縮尺 1:28 000　湾 1:10 000　港 1:6 000', 706, 270, 7.8, { a: 'left' }); T('水深はメートル。囲みは停泊中の船', 706, 281, 7.8, { a: 'left' }); T('ゲーム用の海図です。', 706, 300, 8.6, { a: 'left', c: MG, w: 700 }); T('実際の航海には使えません。', 706, 312, 8.6, { a: 'left', c: MG, w: 700 });
  for (const u of [225, 450, 675]) { const g = x.createLinearGradient(u - 4, 0, u + 4, 0); g.addColorStop(0, 'rgba(60,50,30,0)'); g.addColorStop(.47, 'rgba(60,50,30,.10)'); g.addColorStop(.53, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(u - 4, 0, 8, 340); }      // 折り目
}
