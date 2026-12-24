// 航路。手作業で確認した通過点(海岸線・水深・係留艇の実形に合わせた)を滑らかにつなぐ。ゲーム専用で、実際の航海には使えない。
import { KN } from './boat.js';
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

// [x, z, 上限ノット, 区間]  harbour=港内 / near=沿岸 / open=外海(自動航行の時間短縮を許す) / cape=岬の手前から / bay=湾内
export const LEG1 = {
  id: 'monaco-villefranche', name: 'モナコ → ヴィルフランシュ', from: 'モナコ・エルキュール港', to: 'ヴィルフランシュ湾', end: 'anchor',
  pts: [
    [4636.1, -3493.5, 2.4, 'harbour'], [4656, -3496.3, 2.8, 'harbour'], [4695, -3500, 3, 'harbour'], [4750, -3489, 3, 'harbour'], [4812, -3476, 3, 'harbour'], [4870, -3487, 3, 'harbour'], [4928, -3525, 3, 'harbour'], [4992, -3550, 3, 'near'],
    [5052, -3532, 5.5, 'near'], [5086, -3470, 8, 'near'], [5076, -3385, 11, 'near'], [5022, -3270, 14, 'near'], [4950, -3110, 16, 'near'], [4868, -2920, 17.5, 'near'], [4745, -2700, 20, 'open'], [4540, -2440, 22, 'open'],
    [4180, -2090, 24, 'open'], [3600, -1650, 24, 'open'], [2800, -1200, 24, 'open'], [2000, -950, 24, 'open'], [1200, -800, 24, 'open'], [500, -620, 24, 'open'], [-80, -220, 24, 'open'], [-500, 420, 24, 'open'], [-780, 1200, 24, 'open'], [-1000, 2000, 24, 'open'], [-1330, 2750, 24, 'open'], [-1900, 3380, 24, 'open'],
    [-2700, 3800, 24, 'cape'], [-3420, 3880, 23, 'cape'], [-4000, 3620, 22, 'cape'], [-4360, 3120, 21, 'cape'], [-4500, 2560, 20, 'cape'],
    [-4530, 2050, 19, 'bay'], [-4515, 1600, 18, 'bay'], [-4490, 1220, 15, 'bay'], [-4460, 920, 11, 'bay'], [-4440, 700, 6.5, 'bay'], [-4430, 580, 4, 'bay'],
  ],
  // 通過時に船長が短く伝える(各1回)。at は通過点の番号
  calls: [
    { at: 7.6, text: '防波堤を抜けました。速力を上げます' },
    { at: 12.3, text: '右手の岩の上が、モナコの旧市街です' },
    { at: 20.4, text: '右手の山の頂に、エズの村が見えます' },
    { at: 28.0, text: '岬に近づきます。ここからは等速です', warp: 1 },
    { at: 28.9, text: 'カップ・フェラの灯台です' },
    { at: 31.6, text: 'まもなくヴィルフランシュ湾です。減速します', arrive: true },
  ],
  startShort: 15.4,       // 「港外から」の開始位置(通過点の番号)
};
// 復路。モナコの沖(ラルヴォットの前)に錨を下ろし、夜の街を眺める
export const LEG2 = {
  id: 'villefranche-monaco', name: 'ヴィルフランシュ → モナコ沖', from: 'ヴィルフランシュ湾', to: 'モナコ沖', end: 'anchor',
  pts: [
    [-4430, 580, 4, 'bay'], [-4442, 760, 5.5, 'bay'], [-4460, 1000, 8, 'bay'], [-4490, 1300, 12, 'bay'], [-4515, 1650, 15, 'bay'], [-4530, 2050, 17, 'bay'],
    [-4500, 2560, 18, 'cape'], [-4360, 3120, 19, 'cape'], [-4000, 3620, 20, 'cape'], [-3420, 3880, 22, 'cape'], [-2700, 3800, 24, 'cape'],
    [-1900, 3380, 24, 'open'], [-1330, 2750, 24, 'open'], [-1000, 2000, 24, 'open'], [-780, 1200, 24, 'open'], [-500, 420, 24, 'open'], [-80, -220, 24, 'open'], [500, -620, 24, 'open'], [1200, -800, 24, 'open'], [2000, -950, 24, 'open'], [2800, -1200, 24, 'open'], [3600, -1650, 24, 'open'],
    [4180, -2090, 21, 'near'], [4700, -2500, 20, 'near'], [5150, -2850, 18, 'near'], [5440, -3200, 15, 'near'], [5560, -3500, 11, 'near'], [5565, -3720, 7, 'near'], [5530, -3900, 4.5, 'near'], [5495, -4010, 3.5, 'near'],
  ],
  calls: [
    { at: 5.4, text: '湾を出ます。岬を東へ回ります' },
    { at: 9.2, text: '左手がカップ・フェラの灯台です' },
    { at: 11.3, text: '岬を離れました。速力を上げます' },
    { at: 17.6, text: '左手の山の上がエズの村です' },
    { at: 22.2, text: 'モナコが見えてきました。ここからは等速です', warp: 1 },
    { at: 25.2, text: 'まもなくモナコ沖です。減速します', arrive: true },
  ],
  startShort: 11.5,
};
export const LEGS = [LEG1, LEG2];

export class Path {
  // pts: [x,z,kn,zone]... を約 step(m) 間隔に並べ直し、曲がり角と停止点から速力の上限を決める
  constructor(pts, { step = 4, stopAtEnd = true, dec = 0.17 } = {}) {
    this.wp = pts; const P = this.P = [], n = pts.length, wps = this.wps = [0]; let s = 0;
    const at = i => pts[Math.max(0, Math.min(n - 1, i))];
    for (let i = 0; i < n - 1; i++) {
      const p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2), L = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), m = Math.max(2, Math.ceil(L / step));
      const d1 = Math.sqrt(Math.max(1, Math.hypot(p1[0] - p0[0], p1[1] - p0[1]))), d2 = Math.sqrt(Math.max(1, L)), d3 = Math.sqrt(Math.max(1, Math.hypot(p3[0] - p2[0], p3[1] - p2[1])));
      const T = k => { const a = p1[k], b = p2[k], m1 = i === 0 ? (b - a) : (d2 * ((a - p0[k]) / d1 - (b - p0[k]) / (d1 + d2) + (b - a) / d2)), m2 = i === n - 2 ? (b - a) : (d2 * ((b - a) / d2 - (p3[k] - a) / (d2 + d3) + (p3[k] - b) / d3)); return t => { const t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * a + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * b + (t3 - t2) * m2; }; };
      const fx = T(0), fz = T(1);
      for (let j = i === 0 ? 0 : 1; j <= m; j++) {
        const t = j / m, x = fx(t), z = fz(t); if (P.length) { const q = P[P.length - 1]; s += Math.hypot(x - q.x, z - q.z); }
        P.push({ x, z, s, v: (p1[2] + (p2[2] - p1[2]) * ss(0, 1, t)) * KN, zone: p1[3], w: i + t });
      }
      wps.push(s);
    }
    this.len = s;
    for (let i = 1; i < P.length - 1; i++) {      // 曲率 → 横加速度と回頭角速度の上限
      const a = P[Math.max(0, i - 3)], b = P[i], c = P[Math.min(P.length - 1, i + 3)], h1 = Math.atan2(b.x - a.x, -(b.z - a.z)), h2 = Math.atan2(c.x - b.x, -(c.z - b.z));
      let d = h2 - h1; d = Math.atan2(Math.sin(d), Math.cos(d)); b.k = d / Math.max(1, (c.s - a.s) / 2); const k = Math.abs(b.k);
      if (k > 1e-5) b.v = Math.min(b.v, Math.sqrt(0.55 / k), Math.max(1.2, 0.050 / k));
    }
    P[0].k = P[1].k || 0; P[P.length - 1].k = 0;
    if (stopAtEnd) P[P.length - 1].v = 0;
    P[P.length - 1].ol = 0; for (let i = P.length - 2; i >= 0; i--) P[i].ol = P[i].zone === 'open' ? P[i + 1].ol + P[i + 1].s - P[i].s : 0;      // 外海の残り
    for (let i = P.length - 2; i >= 0; i--) { const a = P[i], b = P[i + 1], q = dec * (0.45 + 0.55 * Math.min(1, b.v / 6)); a.v = Math.min(a.v, Math.sqrt(b.v * b.v + 2 * q * (b.s - a.s))); }
  }
  idx(s) { const P = this.P; let a = 0, b = P.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (P[m].s <= s) a = m; else b = m; } return a; }
  openLeft(s) { const a = this.P[this.idx(Math.min(this.len, Math.max(0, s)))]; return a.ol ? a.ol - (s - a.s) : 0; }
  at(s) { s = Math.min(this.len, Math.max(0, s)); const i = this.idx(s), a = this.P[i], b = this.P[Math.min(this.P.length - 1, i + 1)], t = b.s > a.s ? (s - a.s) / (b.s - a.s) : 0; return { x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t, v: a.v + (b.v - a.v) * t, zone: a.zone, w: a.w + (b.w - a.w) * t, k: a.k || 0, h: Math.atan2(b.x - a.x, -(b.z - a.z)) }; }
  nearest(x, z, hint = null, win = 260) {
    const P = this.P; let i0 = 0, i1 = P.length - 1; if (hint != null) { i0 = this.idx(Math.max(0, hint - win)); i1 = this.idx(Math.min(this.len, hint + win)) + 1; }
    let bs = 0, bd = 1e18; for (let i = i0; i < i1; i++) { const a = P[i], b = P[i + 1]; if (!b) break; const ex = b.x - a.x, ez = b.z - a.z, L = ex * ex + ez * ez || 1, t = Math.min(1, Math.max(0, ((x - a.x) * ex + (z - a.z) * ez) / L)), d = (a.x + ex * t - x) ** 2 + (a.z + ez * t - z) ** 2; if (d < bd) { bd = d; bs = a.s + (b.s - a.s) * t; } }
    return { s: bs, d: Math.sqrt(bd) };
  }
  sOf(w) { const i = Math.min(this.wps.length - 2, Math.max(0, Math.floor(w))); return this.wps[i] + (this.wps[i + 1] - this.wps[i]) * (w - i); }
}
