// 波。長い波は CPU と GPU で同じ式を使い、船の姿勢と見た目の水面を一致させる。
// 位相は船の近くを原点に組み直す(uniforms)ので、GPUの単精度でも崩れない。
const G = 9.81, TAU = Math.PI * 2;
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// 保存済み海況。from は波・風の来る方位(度)。hs=有義波高, tp=ピーク周期
export const SEAS = {
  fair: { id: 'fair', name: '晴天・微風', hs: 0.38, tp: 4.4, from: 188, wind: 3.2, windFrom: 205, cur: 0.20, curTo: 236, cloud: 0.35, seed: 27 },
  calm: { id: 'calm', name: 'べた凪', hs: 0.12, tp: 3.6, from: 180, wind: 1.1, windFrom: 185, cur: 0.12, curTo: 230, cloud: 0.10, seed: 27 },
  swell: { id: 'swell', name: 'うねり', hs: 0.80, tp: 6.4, from: 200, wind: 5.6, windFrom: 225, cur: 0.30, curTo: 240, cloud: 0.55, seed: 27 },
  saved: { id: 'saved', name: '保存済みの海況', hs: 0.14, tp: 2.4, from: 200, wind: 2.1, windFrom: 223, cur: 0.14, curTo: 225, cloud: 0.55, seed: 27 },      // Open-Meteo 2026年9月20日18時(現地) の値
};
export const NWAVE = 18;

export class Waves {
  constructor(sea) { this.t = 0; this.gain = 1; this.set(sea); }
  set(sea) {
    this.sea = sea; const r = rng(sea.seed), w = this.w = [];
    const wp = TAU / sea.tp, dir0 = (sea.from + 180) * Math.PI / 180; let e = 0;
    for (let i = 0; i < NWAVE; i++) {
      const u = (i + 0.5 * r() + 0.25) / NWAVE, om = wp * (0.62 + 2.1 * u * u + 0.45 * u);   // 角周波数: ピーク付近を密に
      const x = om / wp, S = Math.pow(x, -5) * Math.exp(-1.25 * Math.pow(x, -4)) * Math.pow(3.3, Math.exp(-((x - 1) ** 2) / (2 * (x < 1 ? 0.07 : 0.09) ** 2)));
      const dom = wp * (4.2 * u + 0.45) / NWAVE, spread = (0.16 + 0.42 * u) * (r() + r() + r() - 1.5) * 1.7;
      const th = dir0 + spread, k = om * om / G, a = Math.sqrt(2 * Math.max(S, 1e-4) * dom);
      w.push({ kx: Math.sin(th) * k, kz: -Math.cos(th) * k, k, om, a, ph: r() * TAU }); e += a * a / 2;
    }
    const s = sea.hs / (4 * Math.sqrt(e)); let st = 0;
    for (const v of w) { v.a *= s; st += v.a * v.k; }
    this.steep = Math.min(1, 0.72 / Math.max(st, 1e-3)); this.gain = 1;
  }
  // 水の座標 (x,z) の水位。sh = 遮蔽係数
  height(x, z, sh = 1, t = this.t) { let h = 0; for (const v of this.w) h += v.a * Math.cos(v.kx * x + v.kz * z - v.om * t + v.ph); return h * sh * this.gain; }
  slope(x, z, sh = 1, t = this.t) { let a = 0, b = 0; for (const v of this.w) { const s = -v.a * Math.sin(v.kx * x + v.kz * z - v.om * t + v.ph); a += s * v.kx; b += s * v.kz; } return [a * sh * this.gain, b * sh * this.gain]; }
  // GPU 用: 原点(ox,oz)まわりの位相に直す。A: kx,kz,振幅,位相 / B: 尖り
  uniforms(ox, oz, A, B) {
    this.w.forEach((v, i) => { const p = (v.kx * ox + v.kz * oz - v.om * this.t + v.ph) % TAU; A[i * 4] = v.kx; A[i * 4 + 1] = v.kz; A[i * 4 + 2] = v.a * this.gain; A[i * 4 + 3] = p; if (B) B[i] = v.k; });
  }
}
